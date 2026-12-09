"""One-time migration from the verified research twin; runtime never reads that checkout."""
import argparse, hashlib, json, shutil, sys
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

p=argparse.ArgumentParser();p.add_argument('--research-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
r=a.research_root.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
for f in out.rglob('*'):
 if f.is_file():f.chmod(f.stat().st_mode|0o200)
snapshot=r/'gap/force_slide/best51_snapshot';code=r/'gap/grasp_revision/retained23_source'
def cp(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists():dst.chmod(0o644)
 shutil.copy2(src,dst);dst.chmod(0o644)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Portable research kernel, changed only in resource resolution; preserve controller/physics.
legacy=out/'kernel';legacy.mkdir(exist_ok=True)
mods=['policy_eval','sim_util','rec','render','camcal','linkcheck','dims','vega_ctrl','native_exec']
provenance={}
for name in mods:
 src=code/(name+'.py');s=src.read_text();provenance[src.name]=sha(src)
 s=s.replace('Path.home()', 'Path(__import__("os").environ["SIMBENCH_BUNDLE"])')
 (legacy/src.name).write_text(s)
for f in ['scene.xml','servo.json','kincal.json','hang_pose.json','key_holder_cam.json']:
 cp(snapshot/f,out/'environment'/f)
shutil.copytree(snapshot/'cameras',out/'environment/cameras',dirs_exist_ok=True)
# XML assets are resolved relative to XML, not the original workstation.
tree=ET.parse(out/'environment/scene.xml');compiler=tree.getroot().find('compiler');compiler.set('meshdir','../assets');compiler.set('texturedir','../assets');tree.write(out/'environment/scene.xml',encoding='unicode')
shutil.copytree(r/'sim_v1/assets',out/'assets',dirs_exist_ok=True)
cp(r/'ckeval/frames.json',out/'rsr/ckeval/frames.json');cp(r/'out/must1/cab_face.json',out/'rsr/out/must1/cab_face.json')
shutil.copytree(r/'ctl25',out/'rsr/ctl25',ignore=shutil.ignore_patterns('obj','*.so','__pycache__','.git'),dirs_exist_ok=True)
# Replace the original source list with paths relative to the vendored controller.
ctl=out/'rsr/ctl25';(ctl/'py/srcs.txt').write_text('\n'.join(str(Path(x).relative_to(r/'ctl25')) for x in (r/'ctl25/py/srcs.txt').read_text().splitlines())+'\n')
sv=json.loads((snapshot/'servo.json').read_text());ids=sorted(sv['fold']);source_ds=r/'data/datasets/vega-1p-7-yangjae-sr-v1';ds=json.loads((source_ds/'dataset.json').read_text());split=json.loads((source_ds/'record_ids.json').read_text());names={v[:8]:v for vs in split.values() for v in vs}
assert set(ids)<=names.keys()
policy_eval=json.loads((r/'gen/native_v4/sources.json').read_text())['excluded_evaluation_sources']
demos=[]
for rid in ids:
 name=names[rid];actual=next(x for x in (r/'data/records').iterdir() if x.name.startswith(rid));demos.append(dict(id=rid,record_id=name,s3_uri=(ds['source'].rstrip('/')+'/'+name if actual.name==name else 's3://configinc-praxis/data-platform/records/vega-1p-7/catalog/'+actual.name),raw_demonstration_s3_uri='s3://configinc-praxis/data-platform/records/vega-1p-7/catalog/'+name[:36],dataset_record_uri=ds['source'].rstrip('/')+'/'+name,materialized_record_id=actual.name,source_record_sha256=sha(actual/'record.json'),roles=['dynamics_fit','scene_initialization','replay_regression'],dynamics_fold=sv['fold'][rid],original_dataset_split=next(k for k,v in split.items() if name in v),policy_evaluation_start=rid in policy_eval))
# Preserve exact values needed at reset; original recordings stay in private S3.
channels=['vega/measured_position','vega/observed_torso_position','vega/observed_head_position','vega/left_gripper_opening','vega/right_gripper_opening','vega/left_applied_opening','vega/right_applied_opening']
home=next(p for p in (r/'data/records').iterdir() if p.name.startswith('50715e77'))
for name in [names[x] for x in ids]+[home.name]:
 src=next(x for x in (r/'data/records').iterdir() if x.name.startswith(name[:8]))
 t=pq.read_table(src/'channels/vega/measured_position/events.parquet');ts=t['timestamp'].to_numpy().astype('datetime64[us]').astype(np.int64);target=int(ts[0])+100000
 for channel in channels:
  tab=pq.read_table(src/'channels'/channel/'events.parquet');tt=tab['timestamp'].to_numpy().astype('datetime64[us]').astype(np.int64);vv=np.array(tab['values'].to_pylist());j=int(np.clip(np.searchsorted(tt,target),1,len(tt)-1));w=np.clip((target-int(tt[j-1]))/max(int(tt[j]-tt[j-1]),1),0,1);v=vv[j-1]*(1-w)+vv[j]*w
  dest=out/'rsr/data/records'/name/'channels'/channel/'events.parquet';dest.parent.mkdir(parents=True,exist_ok=True)
  pq.write_table(pa.table({'timestamp':pa.array([target-100000,target],type=pa.timestamp('us',tz='UTC')),'values':pa.array([v.tolist(),v.tolist()])}),dest)
# The common policy home keeps the original channels byte-for-byte for exact reset parity.
for channel in channels:
 cp(home/'channels'/channel/'events.parquet',out/'rsr/data/records'/home.name/'channels'/channel/'events.parquet')
cp(Path(__file__).with_name('build_native.py'),out/'bootstrap/build_native.py')
selection=json.loads((r/'data/selection.json').read_text());home_source=next(x['src'] for x in selection if x['id']==home.name)
demos.append(dict(id='50715e77',record_id=home.name,s3_uri=home_source,source_record_sha256=sha(home/'record.json'),roles=['policy_home_initialization'],record_kind='real_inference'))
manifest=dict(schema_version=1,id='lge-demo-padlock',version='0.1.0',backend='mujoco',mujoco_version=__import__('mujoco').__version__,runtime='config_sim_bench.padlock:PadlockEnv',robot=dict(family='vega-1-pro',unit='vega-1p-7',gripper='bilateral Robotiq 2F-85',controller_commit=(ctl/'PRAXIS_MAIN_COMMIT').read_text().strip(),controller_profile='custom_trajectory_target_v1/production_stop_point_open',controller_rate_hz=1000,device_rate_hz=500),dynamics=dict(method='trajectory-identified per-joint FIR plus native controller and MuJoCo position drive',artifact='environment/servo.json',sha256=sha(out/'environment/servo.json'),input_channel='vega/desired_position',target_channel='vega/measured_position',fit_episode_ids=ids,validation='five-fold episode cross-validation',policy_mode='h_all',replay_mode='h[fold[episode]]',arm_stiffness_multiplier=4,identifies_full_rigid_body_dynamics=False,fitting_recipe=dict(lag_seconds='0..0.30 every .01; .35..1.5 every .05',sample_interval_s=.03,free_space_wrench_threshold_N=8,ridge=1e-6,fold_seed=0,historical_fitter_sha256=sha(r/'gap/cmdreplay/servo_fit_cv.py'),refit_tool='tools/fit_response.py')),task=dict(instruction='This is for unlocking the lock',revision='retained23',gate=dict(depth_mm=23,lat_mm=4,ax_deg=20,slot_deg=20,axial_slide=True),pickup_weld=True,success='valid seating, both hands closed, cylinder unlock, on hasp, finite, no pose rejection, preseat penetration <0.5 mm'),protocol=dict(control_hz=10,compute_latency_s=.095,delivery_margin_ms=80,frame_lag_s=.03,max_episode_s=180,action='absolute base-frame left xyz/quat_xyzw/opening + right xyz/quat_xyzw/opening',action_dim=16,quaternion_order='xyzw',opening_range=[0,1],initial_state_ids=ids,evaluation_start_ids=policy_eval,dynamics_fit_overlaps_policy_evaluation=True),demonstrations=demos,source_kernel_sha256=provenance,limitations=['Functional lock coupling: 23 mm gate, 5 degree axial retention, 1 mm withdrawal hysteresis are modeling assumptions.','Temporary key pickup weld is part of this version.','h_all uses all 80 real trajectories, including policy evaluation placements; this is not unseen-dynamics generalization.','Historical command replay: 54/80; alignment oracle 71/71 is not a benchmark score.','Complete camera/geometry calibration fitting episode subsets are not yet fully audited.'],release_status='internal-preview')
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
files={str(f.relative_to(out)):sha(f) for f in sorted(out.rglob('*')) if f.is_file() and f.name!='files.sha256.json' and 'obj' not in f.parts and '__pycache__' not in f.parts and f.suffix!='.so' and f.name!='build.json'}
(out/'files.sha256.json').write_text(json.dumps(files,indent=2)+'\n')
repo=Path(__file__).resolve().parents[1];(repo/'environments/lge-demo-padlock/manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'bundle':str(out),'files':len(files),'demonstrations':len(demos),'bytes':sum(f.stat().st_size for f in out.rglob('*') if f.is_file())}))
