"""Exploratory AP/Ross decomposition; aggregate physical analogues, not causal attribution.
Usage: python region_recovery_decomposition.py SHARD0.zip SHARD1.zip SHARD2.zip OUT
"""
import hashlib, json, sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
PINS=['e432a5acf57042ff26f912831b1de4208aed5c7f8cc01227381af5f3a212f07e','bd65fa9f8e3b66697fa884d606d93b5560cbc9e5668ee2e9ae7add4b53bff96a','53d27d080967c667941e85f996c25b877fa267b9c8f914d6745906703ea58709']
G=['cohort','region','period','multiplier','scenario']; K=G+['model','institution']
PART=['strict_avail','missing_ts_only','missing_sic_only','missing_both','separate_no_joint']
WF='minimal_unique_sst_upper__sss_lower'; TRIPLE='minimal_unique_sic_lower__sst_upper__sss_lower'
MET=['availability','a300','a1000','sic_only_avail','ts_only_avail',WF,TRIPLE]+PART+[f'min{i}{s}' for i in range(4) for s in ('','_within1000','_beyond1000')]
EPS=1e-10

def verify(p,h):
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h
    z=zipfile.ZipFile(p); assert z.testzip() is None
    for line in z.read('SHA256SUMS').decode().splitlines():
        a,n=line.split(maxsplit=1); assert hashlib.sha256(z.read(n.strip().removeprefix('./'))).hexdigest()==a
    return z

def check(t):
    assert np.isfinite(t[MET]).all().all()
    assert (t[MET]>=-EPS).all().all() and (t[MET]<=1+EPS).all().all()
    assert (t.availability<=t.a300+EPS).all() and (t.a300<=t.a1000+EPS).all()
    errors=[abs(sum(t[f'min{i}'] for i in range(4))-1).max(),abs(sum(t[f'min{i}_within1000'] for i in range(4))-t.a1000).max(),abs(sum(t[k] for k in PART)-1).max(),abs(t.strict_avail-t.a1000).max(),abs(t.min0-t.availability).max(),abs(t.min0_beyond1000).max()]
    errors += [abs(t[f'min{i}']-t[f'min{i}_within1000']-t[f'min{i}_beyond1000']).max() for i in range(4)]
    assert max(errors)<EPS
    return float(max(errors))

def main(paths,out):
    z=[verify(p,h) for p,h in zip(paths,PINS,strict=True)]
    receipts=[json.loads(s.read('receipt.json')) for s in z]
    assert [r['shard'] for r in receipts]==[0,1,2] and all(r['status']=='EXECUTED' for r in receipts)
    m=pd.concat([pd.read_csv(s.open('region_model.csv')) for s in z],ignore_index=True)
    b=pd.concat([pd.read_csv(s.open('region_block.csv')) for s in z],ignore_index=True)
    assert m.model.nunique()==27 and m.institution.nunique()==16 and not m.duplicated(K).any() and not b.duplicated(K+['block']).any()
    err=max(check(m),check(b))
    frames={'tile_model':m[K+MET], 'block_model':b.groupby(K,as_index=False)[MET].mean(), 'tile_institution':m.groupby(G+['institution'],as_index=False)[MET].mean()}
    summaries=[]; counts=[]
    for w,f in frames.items():
        f=f[f.region.isin(['AP','Ross'])].copy(); a=f.groupby(G,as_index=False)[MET].mean(); a['weight']=w
        for i in range(4):
            a[f'recovery{i}']=a[f'min{i}_within1000']/a[f'min{i}'].replace(0,np.nan)
            f[f'recovery{i}']=f[f'min{i}_within1000']/f[f'min{i}'].replace(0,np.nan)
        summaries.append(a)
        unit='institution' if w=='tile_institution' else 'model'
        groups=[k for k in G if k!='region']; idx=groups+[unit]
        ap=f[f.region=='AP'].set_index(idx).sort_index(); ro=f[f.region=='Ross'].set_index(idx).sort_index(); assert ap.index.equals(ro.index)
        for i in range(1,4):
            delta=ap[f'recovery{i}']-ro[f'recovery{i}']
            for lab,x in delta.groupby(level=groups):
                x=x.dropna(); pos=int((x>EPS).sum());neg=int((x<-EPS).sum())
                counts.append(dict(zip(groups,lab),weight=w,K=i,n_defined=len(x),positive=pos,negative=neg,tied=len(x)-pos-neg))
    a=pd.concat(summaries,ignore_index=True); assert len(a)==144
    idx=[k for k in G if k!='region']+['weight']; ap=a[a.region=='AP'].set_index(idx).sort_index();ro=a[a.region=='Ross'].set_index(idx).sort_index();assert ap.index.equals(ro.index)
    gap=100*(ap.a1000-ro.a1000); composition=pd.Series(0.,index=gap.index); recovery=composition.copy()
    for i in range(4):
        p,q=ap[f'min{i}'],ro[f'min{i}']; r,s=ap[f'recovery{i}'],ro[f'recovery{i}']; assert r.notna().all() and s.notna().all()
        composition+=100*(p-q)*(r+s)/2;recovery+=100*(r-s)*(p+q)/2
    d=pd.DataFrame({'availability_gap_pp':gap,'composition_pp':composition,'conditional_recovery_pp':recovery})
    d['recovery_gap_K1_pp']=100*(ap.recovery1-ro.recovery1);d['recovery_gap_K2_pp']=100*(ap.recovery2-ro.recovery2);d['recovery_gap_K3_pp']=100*(ap.recovery3-ro.recovery3)
    for col in PART[1:]+[WF,TRIPLE]:d['Ross_minus_AP_'+col+'_pp']=100*(ro[col]-ap[col])
    e1=float(abs(d.availability_gap_pp-d.composition_pp-d.conditional_recovery_pp).max());e2=float(abs(d.availability_gap_pp-sum(d['Ross_minus_AP_'+col+'_pp'] for col in PART[1:])).max());assert max(e1,e2)<EPS
    keys=[k for k in G if k!='scenario']+['weight'];lo=a[a.scenario=='ssp245'].set_index(keys).sort_index();hi=a[a.scenario=='ssp585'].set_index(keys).sort_index();assert lo.index.equals(hi.index)
    c=pd.DataFrame({'moderate300_pct':100*lo.a300,'high300_pct':100*hi.a300,'high1000_pct':100*hi.a1000,'distance_gain_pp':100*(hi.a1000-hi.a300),'emission_penalty_pp':100*(lo.a300-hi.a300),'net_pp':100*(hi.a1000-lo.a300)})
    e3=float(abs(c.net_pp-c.distance_gain_pp+c.emission_penalty_pp).max());assert e3<EPS
    out.mkdir(parents=True,exist_ok=True)
    for name,t in [('regional_recovery',a),('regional_gap_decomposition',d.reset_index()),('paired_recovery_model_signs',pd.DataFrame(counts)),('cross_budget_components',c.reset_index())]:t.to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
    result={'status':'EXECUTED_EXPLORATORY_AGGREGATE','source_sha256':PINS,'max_input_mass_error':err,'max_decomposition_error_pp':max(e1,e2,e3),'n_regional_summaries':len(a),'n_gap_summaries':len(d),'n_cross_budget_summaries':len(c),'limits':'Symmetric arithmetic decomposition of weighted aggregate proportions; conditional recoverability is not a causal mechanism, animal behavior, or adjustment for full historical state differences. Undefined unit ratios excluded from direction counts. Local unique signed patterns not jointly cross-tabulated with wide match status.'}
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main([Path(p) for p in sys.argv[1:4]],Path(sys.argv[4]))
