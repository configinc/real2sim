"""Build pinned native controller sources for the active Python ABI (no robot SDK download)."""
import argparse, concurrent.futures, hashlib, json, os, subprocess, sys, sysconfig
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('bundle',type=Path);p.add_argument('--jobs',type=int,default=2);a=p.parse_args()
root=a.bundle.resolve()/'rsr/ctl25';src=root/'robot-platform/nodes/vega/src';obj=root/'py/obj';obj.mkdir(exist_ok=True)
includes=subprocess.check_output([sys.executable,'-m','pybind11','--includes'],text=True).split()
includes += ['-I'+str(x) for x in [src,root/'robot-platform/nodes/vega/include',root/'deps/eigen-3.4.0',root/'deps/ruckig/include']]
files=[root/x for x in (root/'py/srcs.txt').read_text().splitlines()]
compiler=os.environ.get('CXX','g++');flags=['-O2','-std=c++20','-fPIC','-DNDEBUG','-pthread',*includes]
def build(pair):
 i,f=pair;o=obj/(str(i)+'.o');subprocess.run([compiler,*flags,'-c',str(f),'-o',str(o)],check=True);return str(o)
with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as ex: objects=list(ex.map(build,enumerate(files)))
output=root/'py'/('ctl25'+sysconfig.get_config_var('EXT_SUFFIX'))
subprocess.run([compiler,'-shared','-pthread',*objects,'-o',str(output)],check=True)
(root/'py/build.json').write_text(json.dumps({'python':sys.version,'compiler':subprocess.check_output([compiler,'--version'],text=True).splitlines()[0],'binary':output.name,'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'source_files':{str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}},indent=2))
print(output)
