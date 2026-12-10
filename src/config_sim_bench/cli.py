import argparse, hashlib, importlib, json, tarfile, tempfile
from pathlib import Path
from . import make, __version__
from .registry import environments, register, resolve, verify, registry_home


def hold_action(obs):
    """Compatibility helper for the original padlock example."""
    from .environments.lge_demo_padlock import PadlockEnv
    return PadlockEnv.smoke_action(obs)


def main():
    p=argparse.ArgumentParser(prog='simbench');sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('list')
    for name in ('register','verify'):
        c=sub.add_parser(name);c.add_argument('bundle',type=Path)
    c=sub.add_parser('install');c.add_argument('archive',type=Path);c.add_argument('--sha256',required=True)
    for name in ('inspect','smoke','evaluate'):
        c=sub.add_parser(name);c.add_argument('environment');c.add_argument('--version',help='default: latest installed stable version for this environment')
        if name!='inspect':
            c.add_argument('--images',action='store_true');c.add_argument('--output',type=Path)
        if name=='smoke':c.add_argument('--seconds',type=float,default=.4)
        if name=='evaluate':c.add_argument('--policy',required=True,help='module:function; callable(observation)->16D action');c.add_argument('--episode-ids',nargs='+');c.add_argument('--seed',type=int,default=0)
    a=p.parse_args()
    if a.command=='list':print('\n'.join(environments()));return
    if a.command in ('register','verify'):
        d=(register if a.command=='register' else verify)(a.bundle);print(json.dumps({'id':d['id'],'version':d['version'],'verified':True}));return
    if a.command=='install':
        if hashlib.sha256(a.archive.read_bytes()).hexdigest()!=a.sha256:raise ValueError('Archive checksum mismatch')
        home=registry_home();home.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=home) as tmp:
            root=Path(tmp)
            with tarfile.open(a.archive,'r:gz') as tf:
                members=tf.getmembers()
                if any(not (root/m.name).resolve().is_relative_to(root) or not (m.isfile() or m.isdir()) for m in members):raise ValueError('Unsafe archive member')
                tf.extractall(root,filter='data')
            d=verify(root);dest=home/'bundles'/d['id']/d['version'];dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists():
                if any((dest/name).read_bytes() != (root/name).read_bytes() for name in ('manifest.json', 'files.sha256.json')):raise ValueError('Version content conflict')
                verify(dest)
            else:root.rename(dest)
            register(dest)
        print(dest);return
    root,d=resolve(a.environment,a.version)
    version=d['version']
    if a.command=='inspect':print(json.dumps(d,indent=2));return
    rows=[]
    if a.command=='smoke':ids=[d['protocol']['evaluation_start_ids'][0]];horizon=a.seconds
    else:
        ids=a.episode_ids or d['protocol']['evaluation_start_ids'];module,fun=a.policy.split(':');policy=getattr(importlib.import_module(module),fun);horizon=None
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate evaluation starts')
    for i,rid in enumerate(ids):
        with make(a.environment,version=version,images=a.images,max_episode_s=horizon) as env:
            if a.command=='smoke':policy=getattr(env,'smoke_action',hold_action)
            obs,info=env.reset(seed=getattr(a,'seed',0)+i,options={'episode_id':rid});steps=0
            while True:
                obs,reward,terminated,truncated,info=env.step(policy(obs));steps+=1
                if terminated or truncated:break
            rows.append({'episode_id':rid,'steps':steps,'observation_image_shapes':{k:list(v.shape) for k,v in obs['images'].items()},'terminated':terminated,'truncated':truncated,**info})
    package_dir=Path(__file__).parent
    runtime_files=sorted(package_dir.rglob('*.py'))
    runtime_hash=hashlib.sha256(b''.join(f.relative_to(package_dir).as_posix().encode()+f.read_bytes() for f in runtime_files)).hexdigest()
    result={'runtime_version':__version__,'runtime_sha256':runtime_hash,'environment':a.environment,'version':version,'manifest_sha256':hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest(),'protocol':'smoke' if a.command=='smoke' else 'closed-loop','policy':getattr(a,'policy','hold_action'),'images':a.images,'seed':getattr(a,'seed',0),'expected':len(ids),'completed':len(rows),'successes':sum(x['success'] for x in rows),'rows':rows}
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
