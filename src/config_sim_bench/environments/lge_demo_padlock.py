"""Isolated step interface around the pinned retained23 physics/control kernel.

One worker per instance isolates the research kernel's module globals and native controller.
The caller sees observations, never the demonstration's future actions or object ground truth.
"""
import io
import hashlib
import json
import sysconfig
import multiprocessing as mp
import os
from pathlib import Path
import sys
import traceback
import numpy as np
from PIL import Image


def score(result, log):
    t=result.get('t_engaged');closed=False
    if t is not None:
        j=max(0,int(np.searchsorted(log['t'],t,side='right')-1))
        closed=bool(log['cmdL'][j,7]<=.5 and log['cmdR'][j,7]<=.5)
    valid=bool(t is not None and closed and result.get('finite') and result.get('on_hasp')
               and result.get('executor',{}).get('pose_fail',1)==0
               and result.get('preseat_lock_contact',{}).get('max_penetration_mm',float('inf'))<.5)
    return {'inserted':valid,'success':bool(valid and result.get('unlocked')),
            'raw_unlocked':bool(result.get('unlocked')),'both_hands_closed_at_seating':closed}


def _worker(pipe, bundle, spec, rid, images, horizon):
    try:
        os.environ['SIMBENCH_BUNDLE']=bundle
        os.environ['KINCAL_FILE']=str(Path(bundle)/'environment/kincal.json')
        os.environ['CAMCAL_DIR']=str(Path(bundle)/'environment/cameras')
        # Experimental environment variables must not silently alter a benchmark version.
        for key in list(os.environ):
            if key.startswith(('VEGA_','HASP_','KEY_','LOCK_','DIAGNOSTIC_')) or key=='KINCAL':os.environ.pop(key,None)
        native=Path(bundle)/'rsr/ctl25/py'
        binary=native/('ctl25'+sysconfig.get_config_var('EXT_SUFFIX'))
        if not binary.is_file() or not (native/'build.json').is_file():
            raise RuntimeError('Build native controller first: python BUNDLE/bootstrap/build_native.py BUNDLE')
        build=json.loads((native/'build.json').read_text())
        if build['sha256']!=hashlib.sha256(binary.read_bytes()).hexdigest():raise RuntimeError('Native controller binary hash mismatch')
        sys.path.insert(0,str(Path(bundle)/'kernel'))
        import mujoco
        if mujoco.__version__!=spec['mujoco_version']:raise RuntimeError('MuJoCo version differs from environment manifest')
        import policy_eval as pe
        if not images:pe.CAMS={}
        class Bridge:
            def __init__(self):self.states={};self.frames={}
            def call(self,msg):
                if msg['op']=='start':
                    return {'spec':{'model':'simbench-policy','state_parts':['ft'],'delivery_margin_ms':80,'committed_ms':100,'frame_channels':[]}}
                if msg['op']=='feed':
                    for ch,t,v in msg['states']:self.states[ch]=(t,v)
                    for ch,t,v in msg['frames']:self.frames[ch]=(t,v)
                    return {'ok':True}
                if msg['op']=='published':return {'ok':True}
                if msg['op']=='tick':
                    pipe.send(('observation',{'timestamp_us':msg['t_us'],'states':self.states,'frames':self.frames}))
                    op,action=pipe.recv()
                    if op=='close':raise SystemExit()
                    if op!='action':raise ValueError('Unexpected worker operation')
                    return {'kind':'proposal','times_us':{'bimanual':[msg['t_us']+200000]},'actions':{'bimanual':[action]},'compute_us':95000,'progress':None}
                raise ValueError(msg['op'])
        bridge=Bridge();pe.Client=lambda _:bridge
        env=Path(bundle)/'environment'
        pe.SIMCFG.update(hang_file=str(env/'hang_pose.json'),key_cam=str(env/'key_holder_cam.json'),gate=spec['task']['gate'])
        result,log,_ticks,_video=pe.run(None,rid,t_max=horizon,scene=str(env/'scene.xml'),key_weld=True,arm_stiff=4,servo=pe.load_servo(env/'servo.json'),executor={'kind':'native','arm':'fir'},after_release=5)
        pipe.send(('terminal',{'result':result,'metrics':{**score(result,log),'trajectory_sha256':hashlib.sha256(log['qpos'].tobytes()).hexdigest()}}))
    except (EOFError,BrokenPipeError,SystemExit):pass
    except BaseException:
        try:pipe.send(('error',traceback.format_exc()))
        except (EOFError,BrokenPipeError):pass
    finally:pipe.close()


class PadlockEnv:
    """reset(seed, options) and step(action) use the Gymnasium five-value convention.

    Actions: 16 absolute coordinates in robot base frame, xyzw quaternions, opening 0..1.
    One step is 100 ms simulation time. The fixed 200 ms command application offset includes
    the benchmark's 95 ms compute delay and 85 ms delivery threshold. Wall-clock client speed
    does not change physics. RGB frames retain the original 30 ms observation lag.
    """
    @staticmethod
    def smoke_action(obs):
        state = obs['state']
        return np.r_[state['left_arm/pose'], state['left_gripper/opening'],
                     state['right_arm/pose'], state['right_gripper/opening']]

    def __init__(self,bundle,spec,*,images=True,max_episode_s=None,timeout_s=120):
        self.bundle=Path(bundle);self.spec=spec;self.images=images
        self.horizon=float(max_episode_s or spec['protocol']['max_episode_s'])
        if not .2<=self.horizon<=spec['protocol']['max_episode_s']:raise ValueError('Invalid episode horizon')
        self.timeout=float(timeout_s);self.process=None;self.pipe=None;self.done=True;self.last=None
    def reset(self,*,seed=None,options=None):
        self.close();options=options or {};ids=self.spec['protocol']['evaluation_start_ids']
        rid=options.get('episode_id') or str(np.random.default_rng(seed).choice(ids))
        if rid not in self.spec['protocol']['initial_state_ids']:raise ValueError('Unknown episode_id: '+rid)
        self.rid=rid
        parent,child=mp.get_context('spawn').Pipe();self.pipe=parent
        self.process=mp.get_context('spawn').Process(target=_worker,args=(child,str(self.bundle),self.spec,rid,self.images,self.horizon),daemon=True)
        self.process.start();child.close();self.done=False
        kind,payload=self._receive()
        if kind!='observation':self.close();raise RuntimeError('Episode ended before its first observation')
        self.last=self._decode(payload)
        return self.last,self._info()
    def _receive(self):
        if not self.pipe.poll(self.timeout):self.close();raise TimeoutError('Simulator worker timeout')
        try:kind,value=self.pipe.recv()
        except EOFError:self.close();raise RuntimeError('Simulator worker exited unexpectedly') from None
        if kind=='error':self.close();raise RuntimeError(value)
        return kind,value
    def _decode(self,payload):
        states={k:np.array(v[1],dtype=np.float64) for k,v in payload['states'].items()}
        frames={k:np.asarray(Image.open(io.BytesIO(v[1])).convert('RGB')).copy() for k,v in payload['frames'].items()}
        return {'timestamp_us':payload['timestamp_us'],'state':states,'images':frames,
                'state_timestamps_us':{k:v[0] for k,v in payload['states'].items()},
                'image_timestamps_us':{k:v[0] for k,v in payload['frames'].items()}}
    def _info(self):
        return {'environment':self.spec['id'],'version':self.spec['version'],'episode_id':self.rid,'dynamics_sha256':self.spec['dynamics']['sha256'],'success':False}
    def step(self,action):
        if self.done:raise RuntimeError('Call reset before step; terminated episodes cannot be stepped')
        v=np.asarray(action,dtype=float)
        if v.shape!=(16,) or not np.isfinite(v).all():raise ValueError('Expected finite 16D action')
        if np.any(v[[7,15]]<0) or np.any(v[[7,15]]>1):raise ValueError('Opening must be in [0,1]')
        if any(abs(np.linalg.norm(v[s])-1)>.001 for s in (slice(3,7),slice(11,15))):raise ValueError('Quaternion must be unit length, xyzw')
        self.pipe.send(('action',v.tolist()));kind,payload=self._receive();info=self._info()
        if kind=='observation':
            self.last=self._decode(payload);return self.last,0.,False,False,info
        if kind!='terminal':raise RuntimeError('Unexpected simulator response')
        self.done=True;info.update(payload['metrics']);info['result']=payload['result']
        # Success/drop ends the task; reaching the fixed time limit truncates it.
        truncated=bool(payload['result']['sim_s']>=self.horizon-0.002 and not info['success'])
        return self.last,float(info['success']),not truncated,truncated,info
    def close(self):
        if self.pipe is not None:
            try:self.pipe.send(('close',None))
            except (BrokenPipeError,EOFError,OSError):pass
        if self.process is not None:
            self.process.join(3)
            if self.process.is_alive():self.process.terminate();self.process.join(3)
        if self.pipe is not None:self.pipe.close()
        self.process=None;self.pipe=None;self.done=True
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
