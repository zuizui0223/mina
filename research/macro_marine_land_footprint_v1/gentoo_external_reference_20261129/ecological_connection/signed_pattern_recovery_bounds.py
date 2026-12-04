"""Identified bounds on signed-pattern conditional recovery using archived marginals.
Run: python signed_pattern_recovery_bounds.py SHARD0.zip SHARD1.zip SHARD2.zip OUTPUT.csv
No assumptions about allocation of recovered queries within a minimum-cardinality class.
"""
import hashlib,sys,zipfile
from pathlib import Path
import numpy as np,pandas as pd
PINS=['e432a5acf57042ff26f912831b1de4208aed5c7f8cc01227381af5f3a212f07e','bd65fa9f8e3b66697fa884d606d93b5560cbc9e5668ee2e9ae7add4b53bff96a','53d27d080967c667941e85f996c25b877fa267b9c8f914d6745906703ea58709']
G=['cohort','region','period','scenario','multiplier'];K=G+['model','institution']
PATTERNS=[('sst_upper__sss_lower',2),('sic_lower__sst_upper__sss_lower',3)]
def main(paths,out):
    ms=[];bs=[]
    for p,pin in zip(paths,PINS,strict=True):
        assert hashlib.sha256(p.read_bytes()).hexdigest()==pin
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            for line in z.read('SHA256SUMS').decode().splitlines():
                h,n=line.split(maxsplit=1)
                assert hashlib.sha256(z.read(n.strip().removeprefix('./'))).hexdigest()==h
            ms.append(pd.read_csv(z.open('region_model.csv')))
            bs.append(pd.read_csv(z.open('region_block.csv'),dtype={'block':str}))
    m=pd.concat(ms).query('region in ["AP","Ross"]')
    b=pd.concat(bs).query('region in ["AP","Ross"]')
    assert m.model.nunique()==27 and not m.duplicated(K).any() and not b.duplicated(K+['block']).any()
    rows=[]
    for pattern,k in PATTERNS:
        col='minimal_unique_'+pattern;km=f'min{k}';r=f'min{k}_within1000'
        def limits(t):
            assert (t[col]<=t[km]+1e-10).all() and (t[r]<=t[km]+1e-10).all()
            t=t.copy();t['mass']=t[col];t['lo']=(t[col]+t[r]-t[km]).clip(lower=0);t['hi']=np.minimum(t[col],t[r]);return t
        a=limits(m);z=limits(b);v=['mass','lo','hi']
        for w,t in [('tile_model',a),('block_model',z.groupby(K,as_index=False)[v].mean()),('tile_institution',a.groupby(G+['institution'],as_index=False)[v].mean())]:
            x=t.groupby(G,as_index=False)[v].mean();x['lower']=x.lo/x.mass.replace(0,np.nan);x['upper']=x.hi/x.mass.replace(0,np.nan);x['weight']=w;x['pattern']=pattern;rows.append(x)
    d=pd.concat(rows,ignore_index=True);k=[c for c in G if c!='region']+['weight','pattern']
    ap=d.query('region=="AP"').set_index(k);ro=d.query('region=="Ross"').set_index(k)
    assert ap.index.equals(ro.index)
    x=pd.DataFrame({'AP_mass':ap.mass,'Ross_mass':ro.mass,'AP_lower':ap.lower,'AP_upper':ap.upper,'Ross_lower':ro.lower,'Ross_upper':ro.upper})
    x['delta_lower']=x.AP_lower-x.Ross_upper;x['delta_upper']=x.AP_upper-x.Ross_lower;x=x.reset_index()
    for name in ['AP','Ross']:
        assert (x[name+'_lower'].dropna()>=-1e-10).all()
        assert (x[name+'_upper'].dropna()<=1+1e-10).all()
    out.parent.mkdir(exist_ok=True,parents=True);x.to_csv(out,index=False,float_format='%.12g')
    print(x.query('cohort=="recorded" and period=="2081-2100" and scenario=="ssp585" and multiplier==1 and weight=="tile_model"').to_string(index=False))
if __name__=='__main__':main([Path(p) for p in sys.argv[1:4]],Path(sys.argv[4]))
