"""Read source object metadata only; no demonstration/video downloads."""
import argparse,concurrent.futures,json
from pathlib import Path
from urllib.parse import urlparse
import boto3
p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('--profile',default='doyeol');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
c=boto3.Session(profile_name=a.profile,region_name='us-west-2').client('s3')
def one(d):
 u=urlparse(d['s3_uri']);key=u.path.strip('/')+'/record.json'
 try:
  h=c.head_object(Bucket=u.netloc,Key=key)
  return {'id':d['id'],'s3_uri':d['s3_uri'],'exists':True,'etag':h['ETag'],'version_id':h.get('VersionId'),'bytes':h['ContentLength']}
 except Exception as e:return {'id':d['id'],'s3_uri':d['s3_uri'],'exists':False,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(8) as ex:rows=list(ex.map(one,json.loads(a.manifest.read_text())['demonstrations']))
a.output.write_text(json.dumps(rows,indent=2));print('sources',len(rows),'verified',sum(x['exists'] for x in rows));assert all(x['exists'] for x in rows)
