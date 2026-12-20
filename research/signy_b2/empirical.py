"""Signy B2, fixed observed seasons only. See AMENDMENT.md."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
import audit
from primary import block_reason
from run_b import read_rows,connect
from model import changes,design,slope
from simulate import bank,errors

DAY=86400000000000

def score(p,ops):
    x,y,w=design(p)
    assert len(ops)>=9500 and np.isfinite(y).all()
    b=slope(x,y,w)
    assert b is not None
    interval=np.percentile(ops@y,[2.5,97.5]).tolist()
    omit={str(s):slope(*design(p[p.season!=s])) for s in sorted(p.season.unique())}
    return dict(m_per_10m=b,interval=interval,omit=omit)

def main():
    rows=read_rows()
    proof=Path('../research/signy_daily/utc_evidence.json')
    manifest=Path('gdex_manifest.csv')
    results=[]
    for h in [0,3]:
        shifted=[(d,s,t+h*(DAY//24),xy,z,r) for d,s,t,xy,z,r in rows]
        ys,xs,ocean,wet=audit.main([(s,t//DAY,xy,None) for _,s,t,xy,_,_ in shifted])
        manifest_copy=Path(f'manifest_{h}.csv')
        manifest_copy.write_bytes(manifest.read_bytes())
        reason=block_reason(proof,manifest) if h==0 else 'hypothetical +3 hour shift'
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
        out=dict(added_hours=h,counts=counts,valid=len(ops),covered_of_2000=calibration,
            manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),source_issue=reason)
        if len(ops)<9500:
            out['status']='rank failure'
        elif reason:
            out['status']='blocked before inference'
        else:
            real=pairs(True)
            assert p.drop(columns='depth').equals(real.drop(columns='depth'))
            out.update(status='verified source B2',**score(real,ops))
        results.append(out)
        print('B2_REPORT',json.dumps(out,default=int,allow_nan=False),flush=True)
    Path('report.json').write_text(json.dumps(results,indent=2,default=int,allow_nan=False)+'\n')

if __name__=='__main__':
    main()
