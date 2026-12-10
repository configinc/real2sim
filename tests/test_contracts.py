import copy, hashlib, json
import numpy as np
import pytest
from config_sim_bench.registry import IntegrityError, manifest, register, resolve, environments
from config_sim_bench.padlock import score, PadlockEnv

@pytest.fixture
def bundle(tmp_path, monkeypatch):
    monkeypatch.setenv('SIMBENCH_HOME',str(tmp_path/'registry'))
    root=tmp_path/'bundle';root.mkdir();(root/'servo.json').write_text('{}')
    m={'runtime':'config_sim_bench.padlock:PadlockEnv','robot':{'family':'fixture','unit':'test-unit'},'task':{},'protocol':{},'backend':'fixture','schema_version':1,'id':'fixture-task','version':'0.1.0','demonstrations':[{'id':'one','s3_uri':'s3://private/record'}], 'dynamics':{'fit_episode_ids':['one'],'artifact':'servo.json','sha256':hashlib.sha256(b'{}').hexdigest()}}
    (root/'manifest.json').write_text(json.dumps(m));seal(root);return root

def seal(root):
    (root/'files.sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.name!='files.sha256.json'}))

def test_registry_roundtrip_and_corruption(bundle):
    register(bundle);assert environments()==['fixture-task@0.1.0'];assert resolve('fixture-task','0.1.0')[0]==bundle
    (bundle/'servo.json').write_text('{"changed":1}')
    with pytest.raises(IntegrityError):resolve('fixture-task','0.1.0')

def test_default_version_is_selected_per_environment(bundle):
    base = manifest(bundle)
    versions = [('fixture-task', '0.2.1'), ('fixture-task', '0.10.0'),
                ('fixture-task', '0.11.0-rc.1'), ('other-task', '2.0.0')]
    for name, version in versions:
        root = bundle.parent / (name + '@' + version)
        root.mkdir()
        (root / 'servo.json').write_text('{}')
        (root / 'manifest.json').write_text(json.dumps({**base, 'id': name, 'version': version}))
        seal(root)
        register(root)

    assert resolve('fixture-task')[1]['version'] == '0.10.0'
    assert resolve('other-task')[1]['version'] == '2.0.0'
    assert resolve('fixture-task', '0.11.0-rc.1')[1]['version'] == '0.11.0-rc.1'

def test_required_source_lineage(bundle):
    p=bundle/'manifest.json';d=json.loads(p.read_text());d['dynamics']['fit_episode_ids']=['missing'];p.write_text(json.dumps(d))
    with pytest.raises(ValueError,match='source demonstrations'):manifest(bundle)

def test_version_immutable(bundle):
    register(bundle);p=bundle/'manifest.json';d=json.loads(p.read_text());d['new']='changed';p.write_text(json.dumps(d));seal(bundle)
    with pytest.raises(IntegrityError,match='bump version'):register(bundle)

def test_registry_path_escape(bundle):
    with pytest.raises(ValueError):resolve('../elsewhere','0.1.0')

@pytest.mark.parametrize('change',[{'on_hasp':False},{'finite':False},{'executor':{'pose_fail':1}},{'preseat_lock_contact':{'max_penetration_mm':.5}},{'t_engaged':None}])
def test_unlock_alone_is_not_success(change):
    r={'t_engaged':.1,'unlocked':True,'on_hasp':True,'finite':True,'executor':{'pose_fail':0},'preseat_lock_contact':{'max_penetration_mm':.1}}
    z={'t':np.array([0,.1,.2]),'cmdL':np.zeros((3,8)),'cmdR':np.zeros((3,8))}
    assert score(r,z)['success'];r.update(change);assert not score(r,z)['success']

def test_released_hand_rejected():
    r={'t_engaged':.1,'unlocked':True,'on_hasp':True,'finite':True,'executor':{'pose_fail':0},'preseat_lock_contact':{'max_penetration_mm':.1}}
    z={'t':np.array([0,.1,.2]),'cmdL':np.ones((3,8)),'cmdR':np.zeros((3,8))};assert not score(r,z)['success']

def test_actions_rejected_before_ipc():
    e=PadlockEnv('.',{'protocol':{'max_episode_s':180}},images=False);e.done=False
    for v in (np.zeros(15),np.full(16,np.nan),np.ones(16),np.zeros(16)):
        with pytest.raises(ValueError):e.step(v)
    e.close()
