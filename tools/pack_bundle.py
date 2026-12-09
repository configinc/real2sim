"""Deterministic source bundle; archive hash pins the manifest and all assets."""
import argparse,gzip,hashlib,json,tarfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('bundle',type=Path);p.add_argument('archive',type=Path);a=p.parse_args()
files=json.loads((a.bundle/'files.sha256.json').read_text());names=sorted([*files,'files.sha256.json'])
a.archive.parent.mkdir(parents=True,exist_ok=True)
with a.archive.open('wb') as out,gzip.GzipFile(filename='',mode='wb',fileobj=out,mtime=0) as gz,tarfile.open(fileobj=gz,mode='w') as tf:
 for name in names:
  f=a.bundle/name
  if name in files and hashlib.sha256(f.read_bytes()).hexdigest()!=files[name]:raise ValueError('Changed bundle file '+name)
  i=tf.gettarinfo(str(f),arcname=name);i.uid=i.gid=0;i.uname=i.gname='';i.mtime=0;i.mode=0o644
  with f.open('rb') as src:tf.addfile(i,src)
digest=hashlib.sha256(a.archive.read_bytes()).hexdigest();a.archive.with_suffix(a.archive.suffix+'.sha256').write_text(digest+'  '+a.archive.name+'\n');print(digest)
