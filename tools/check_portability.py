"""Verify independent reset determinism and block accidental research-tree file reads."""
from pathlib import Path
import json,sys
import numpy as np
from config_sim_bench import make
from config_sim_bench.cli import hold_action

# Inherited by spawned workers: imports from the installed Python runtime are allowed,
# original task data, calibration, source and controller artifacts are forbidden.
def audit(event,args):
 if event=='open' and isinstance(args[0],str):
  p=str(Path(args[0]).absolute())
  forbidden=['/home/doyeol/rsr/data/','/home/doyeol/rsr/gap/','/home/doyeol/rsr/ctl25/','/home/doyeol/rsr/sim_v1/','/home/doyeol/rsr/ckeval/','/home/doyeol/rsr/out/']
  if any(p.startswith(x) for x in forbidden):raise RuntimeError('Nonportable dependency: '+p)
sys.addaudithook(audit)

def main():
 rows=[]
 for _ in range(2):
  with make('lge-demo-padlock',images=False,max_episode_s=.4) as e:
   obs,_=e.reset(seed=12,options={'episode_id':'02801f02'});initial={k:v.copy() for k,v in obs['state'].items()}
   while True:
    obs,_,done,truncated,info=e.step(hold_action(obs))
    if done or truncated:break
   rows.append((initial,info))
 assert all(np.array_equal(rows[0][0][k],rows[1][0][k]) for k in rows[0][0])
 assert rows[0][1]['trajectory_sha256']==rows[1][1]['trajectory_sha256']
 print(json.dumps({'deterministic':True,'research_file_access_blocked':True,'trajectory_sha256':rows[0][1]['trajectory_sha256'],'pose_rejections':rows[0][1]['result']['executor']['pose_fail']}))
if __name__=='__main__':main()
