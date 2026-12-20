"""Exploratory two-clock sensitivity. No assumption certifies the BAS clock."""
from empirical import score,DAY,read_rows,connect,changes,design,bank,errors
import numpy as np
import pandas as pd
from pathlib import Path
import hashlib,json,audit
pins={0:'a4c73ed0ad45c164dec92d0c25b8e9a266b0dbea9dd0017ec9baf31e3ac924e3',
      3:'63a1cb52ac5547a34bf26efa32b22018bb4401d03feb8f72ed508ad4749772d1'}

def main():
    rows=read_rows()
    manifest=Path('gdex_manifest.csv')
    pending=[]
    members={}
    for h in [0,3]:
        shifted=[(d,s,t+h*(DAY//24),xy,z,r) for d,s,t,xy,z,r in rows]
        ys,xs,ocean,wet=audit.main([(s,t//DAY,xy,None) for _,s,t,xy,_,_ in shifted])
        manifest_copy=Path(f'manifest_{h}.csv')
        manifest_copy.write_bytes(manifest.read_bytes())
        assert hashlib.sha256(manifest.read_bytes()).hexdigest()==pins[h]
        first=min(int(t.min())//DAY for _,_,t,*_ in shifted if len(t))
        last=max(int(t.max())//DAY for _,_,t,*_ in shifted if len(t))
        cube=np.full((last-first+1,len(ys),len(xs)),np.nan)
        for day,v in ocean.items():
            cube[day-first]=v.reshape(len(ys),len(xs))
        def pairs(observed):
            f=pd.concat([connect((d,s,t,xy,z if observed else np.zeros(len(t)),r),(ys,xs,first,cube))
                         for d,s,t,xy,z,r in shifted],ignore_index=True)
            p=changes(f)
            expected={(rows[i][0],s,c,t) for i,s,ps in wet for t,c in ps}
            assert len(p)==len(expected) and set(zip(p.dep,p.season,p.cell,p.day))==expected
            if not observed:
                groups=f.loc[np.isfinite(f.mld)&(f.mld>0)].groupby(['dep','season','cell','day']).groups
                members[h]={(d,s,c,t):(tuple(groups[d,s,c,t-1]),tuple(groups[d,s,c,t])) for d,s,c,t in expected}
            return p
        p=pairs(False)
        counts=[len(p),p.dep.nunique(),p.season.nunique(),p.day.nunique(),p.cell.nunique(),
            (p.day//7).nunique(),len(p.loc[p.mld.abs()>=2,['cell','day']].drop_duplicates())]
        assert counts=={0:[407,90,4,89,60,24,253],3:[380,83,4,79,57,22,226]}[h]
        x,y,w=design(p)
        assert not y.any() and np.linalg.matrix_rank(x)==x.shape[1]
        ops=bank(p,x,w,'stratified')
        if h==0: assert len(ops)==9778
        calibration={}
        for kind,e in errors(p):
            lo,hi=np.percentile(ops@e,[2.5,97.5],axis=0,overwrite_input=True)
            calibration[kind]=int(((lo<=0)&(hi>=0)).sum())

        assert len(ops)=={0:9778,3:9704}[h]
        assert list(calibration.values())=={0:[1993,1987,1977,1989],3:[1995,1990,1981,1991]}[h]
        real=pairs(True)
        assert p.drop(columns='depth').equals(real.drop(columns='depth'))
        pending.append((real,ops,dict(added_hours=h,counts=counts,valid=len(ops),
                      covered_of_2000=calibration,manifest_sha256=pins[h])))
    shared=members[0].keys() & members[3].keys()
    results=dict(status='Exploratory B2 only. Absolute BAS time unresolved.',
        common_keys=len(shared),identical_peak_members=sum(members[0][k]==members[3][k] for k in shared),
        common_deployments=len({k[0] for k in members[0]} & {k[0] for k in members[3]}),scenarios=[])
    for real,ops,out in pending:
        out.update(score(real,ops))
        x,y,w=design(real)
        # Independent weighted residualization check of the reported point estimate.
        a=np.sqrt(w)
        z=x[:,1:]*a[:,None]
        q=np.linalg.qr(z,mode='reduced')[0]
        r=x[:,0]*a
        r-=q@(q.T@r)
        assert abs(float(r@(a*y)/(r@r))-out['m_per_10m'])<1e-8
        lo,hi=out['interval']
        out['direction']='positive' if lo>0 else 'negative' if hi<0 else 'unresolved'
        results['scenarios'].append(out)
    report=json.dumps(results,allow_nan=False,default=int)
    Path('report.json').write_text(report+'\n')
    print('DUAL_REPORT',report)

if __name__=='__main__':
    main()
