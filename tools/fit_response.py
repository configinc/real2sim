"""Refit command-to-motion FIR from manifest-pinned recordings; no MuJoCo required.

Equivalent sufficient-statistic ridge regression to the historical fitter. Full recordings
are explicit inputs; compact reset snapshots in a release bundle are not fitting data.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq


def read(root,channel):
    t=pq.read_table(root/'channels'/channel/'events.parquet',columns=['timestamp','values'])
    return np.array([x.timestamp() for x in t['timestamp'].to_pylist()]),np.array(t['values'].to_pylist(),dtype=float)


def samples(root,lags):
    td,qd=read(root,'vega/desired_position');tm,qm=read(root,'vega/measured_position')
    g=np.arange(max(td[0],tm[0])+lags[-1]+.2,min(td[-1],tm[-1])-.5,.03)
    if len(g)==0:raise ValueError('Recording too short for FIR fitting')
    interp=lambda tt:np.stack([np.interp(tt,td,qd[:,j]) for j in range(14)],axis=-1)
    cmd=interp(g);meas=np.stack([np.interp(g,tm,qm[:,j]) for j in range(14)],axis=-1)
    free=np.ones(len(g),dtype=bool)
    for side in ('left','right'):
        tf,w=read(root,'vega/'+side+'_wrench_wrist');force=np.stack([np.interp(g,tf,w[:,j]) for j in range(3)],axis=-1)
        free &= np.linalg.norm(force,axis=-1)<8
    x=np.stack([interp(g-lag)-cmd for lag in lags],axis=1)[free];y=(meas-cmd)[free]
    if not len(y) or not np.isfinite(x).all() or not np.isfinite(y).all():raise ValueError('No valid free-space samples')
    return x,y


def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--records',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    m=json.loads(a.manifest.read_text());demos={d['id']:d for d in m['demonstrations']};ids=m['dynamics']['fit_episode_ids']
    lags=np.r_[np.arange(0,.301,.01),np.arange(.35,1.501,.05)];stats={};counts={}
    for rid in ids:
        d=demos[rid];root=a.records/d.get('materialized_record_id',d['record_id'])
        if hashlib.sha256((root/'record.json').read_bytes()).hexdigest()!=d['source_record_sha256']:raise ValueError('Source manifest mismatch: '+rid)
        x,y=samples(root,lags);stats[rid]=(np.einsum('tlj,tmj->jlm',x,x),np.einsum('tlj,tj->jl',x,y));counts[rid]=len(y)
    fold={rid:demos[rid]['dynamics_fold'] for rid in ids}
    def fit(selected):
        aa=sum(stats[r][0] for r in selected);bb=sum(stats[r][1] for r in selected)
        return np.linalg.solve(aa+1e-6*np.eye(len(lags)),bb[...,None])[...,0].tolist()
    result={'lags':lags.tolist(),'fold':fold,'h':[fit([r for r in ids if fold[r]!=f]) for f in range(5)],'h_all':fit(ids),'sample_counts':counts,'source_manifest_sha256':hashlib.sha256(a.manifest.read_bytes()).hexdigest(),'note':'Episode cross-fitted FIR; wrench norm <8 N, 30 ms sampling, ridge 1e-6; candidate artifact, not automatically adopted.'}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2))
    print('Wrote candidate response model; evaluate held-out tracking before releasing a new environment version.')
if __name__=='__main__':main()
