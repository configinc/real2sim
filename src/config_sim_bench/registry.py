"""Versioned environment registry. No implicit downloads or workstation paths."""
import hashlib
import json
import os
from pathlib import Path
import re
from packaging.version import InvalidVersion, Version

class IntegrityError(ValueError): pass

def manifest(bundle):
    root=Path(bundle).resolve()
    data=json.loads((root/'manifest.json').read_text())
    if data.get('schema_version')!=1: raise ValueError('Unsupported environment manifest schema')
    for k in ('id','version'):
        if not re.fullmatch(r'[a-z0-9][a-z0-9._-]*',data.get(k,'')):raise ValueError('Invalid '+k)
    for key in ('runtime','robot','task','protocol','backend'):
        if key not in data:raise ValueError('Missing environment field: '+key)
    if not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_.]*:[a-zA-Z_][a-zA-Z0-9_]*',data['runtime']):raise ValueError('Invalid runtime entry point')
    if not all(data['robot'].get(k) for k in ('family','unit')):raise ValueError('Robot family and physical unit are required')
    demos=data.get('demonstrations',[])
    if not demos or any(not d.get('s3_uri','').startswith('s3://') for d in demos):raise ValueError('Every environment requires demonstration S3 provenance')
    ids=[d['id'] for d in demos]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate demonstration IDs')
    protocol=data['protocol']
    if not set(protocol.get('evaluation_start_ids',[]))<=set(protocol.get('initial_state_ids',[])):raise ValueError('Evaluation starts must be registered initial states')
    dyn=data['dynamics']
    if not dyn['fit_episode_ids'] or not set(dyn['fit_episode_ids'])<=set(ids):raise ValueError('Dynamics fitting episodes must resolve to source demonstrations')
    if Path(dyn['artifact']).is_absolute():raise IntegrityError('Artifact must be bundle-relative')
    artifact=root/dyn['artifact']
    if not artifact.resolve().is_relative_to(root):raise IntegrityError('Artifact escapes bundle')
    if hashlib.sha256(artifact.read_bytes()).hexdigest()!=dyn['sha256']:raise IntegrityError('Dynamics hash mismatch')
    return data

def verify(bundle):
    root=Path(bundle).resolve();data=manifest(root)
    lock=json.loads((root/'files.sha256.json').read_text())
    if 'manifest.json' not in lock:raise IntegrityError('Manifest is not in bundle file lock')
    for name,digest in lock.items():
        f=root/name
        if not f.resolve().is_relative_to(root):raise IntegrityError('Bundle path traversal')
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=digest:raise IntegrityError('File hash mismatch: '+name)
    return data

def registry_home():
    return Path(os.environ.get('SIMBENCH_HOME',Path.home()/'.cache/config-sim-bench'))

def register(bundle):
    root=Path(bundle).resolve();data=verify(root)
    dest=registry_home()/'registry'/data['id']/(data['version']+'.json');dest.parent.mkdir(parents=True,exist_ok=True)
    identity=hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest()
    if dest.exists():
        previous=json.loads(dest.read_text())
        if previous['manifest_sha256']!=identity or previous.get('files_lock_sha256')!=hashlib.sha256((root/'files.sha256.json').read_bytes()).hexdigest():raise IntegrityError('Version already registered with different content; bump version')
    temp=dest.with_suffix('.tmp');temp.write_text(json.dumps({'bundle':str(root),'manifest_sha256':identity,'files_lock_sha256':hashlib.sha256((root/'files.sha256.json').read_bytes()).hexdigest()}));temp.replace(dest)
    return data

def resolve(env_id,version=None):
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]*',env_id):raise ValueError('Invalid environment identity')
    directory=registry_home()/'registry'/env_id
    if version is None:
        versions=[]
        for candidate in directory.glob('*.json'):
            try:
                parsed=Version(candidate.stem)
            except InvalidVersion:
                continue
            versions.append((parsed,candidate.stem))
        if not versions:
            raise FileNotFoundError(f'No version of {env_id} is installed for automatic selection; specify --version or register a bundle')
        stable=[entry for entry in versions if not entry[0].is_prerelease and not entry[0].is_devrelease]
        version=max(stable or versions)[1]
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]*',version):raise ValueError('Invalid environment identity')
    path=directory/(version+'.json')
    if not path.exists():raise FileNotFoundError(f'{env_id}@{version} is not installed; run simbench register BUNDLE')
    row=json.loads(path.read_text());root=Path(row['bundle']);data=verify(root)
    if hashlib.sha256((root/'files.sha256.json').read_bytes()).hexdigest()!=row['files_lock_sha256']:raise IntegrityError('Registered file lock changed')
    if hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest()!=row['manifest_sha256']:raise IntegrityError('Registered manifest changed')
    return root,data

def environments():
    root=registry_home()/'registry'
    return sorted(str(p.relative_to(root)).removesuffix('.json').replace('/','@') for p in root.glob('*/*.json'))
