"""Usage: python analyze.py CENSUS.zip CMIP6.zip V8_EXTRACT.csv OUTPUT_DIR"""
import sys, json, hashlib, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
PINS=['add9f2a4c9a82279a70b4e9edb4156f5dc9d21fbe55122276e5199a02487f38a','c91e3a1126bdb9af2345fe08bcb201b3c21e802cbd2fcfe21db99faa2163c4d0']
LONG='ANNE:171:363.5 ARDL:1134:384 BISC:1665:544.5 BRDM:2561:4343 BRDN:24565:45572 BRDS:9788.5:16764 CHAL:40896:47169 CMID:4138:13185 CRZE:17555:29800 CRZW:105103:251250 CSOU:13219:27292 INEX:21137:34358 LLAN:5522:2354 MAND:14867:24721 NORF:8994:13408 PETE:742:238 PGEO:36103:47058 PHIL:4936:13460 PLEN:0:0 PTHO:9731:3782 ROYD:3411:3058 WHEA:2111.5:1907 WOOD:1501.5:2925'
SHORT='ARDL:409:381 BRDM:3704:4343 BRDN:35077:45572 BRDS:12516:16764 CRZE:24203:29800 CRZW:176342:258031 INEX:30657.5:34358 LLAN:2393:2354 NORF:17913.5:13408 PCHA:11:9 PETE:444.5:238 PGEO:35401:47058 PLEN:0:0 ROYD:2513:3058 WOOD:2728:2925'
EXCLUDED={'BRDM','BRDN','BRDS','CRZE','CRZW','ROYD'}
MODELS=['ACCESS-CM2','BCC-CSM2-MR','CESM2']
FIELDS=['change','baseline_1995_2014','seasonal_mean']
checks=0
def stats(q,field,weight):
    global checks
    x=q[field].to_numpy(float); w=q[weight].to_numpy(float); w=w/w.sum()
    mu=w@x; var=w@((x-mu)**2); pair=.5*np.sum(w[:,None]*w[None,:]*(x[:,None]-x[None,:])**2)
    within=between=0.
    for reg in q.source_region.unique():
        i=q.source_region.to_numpy()==reg; p=w[i].sum()
        if p>0:
            m=w[i]@x[i]/p; within+=w[i]@((x[i]-m)**2); between+=p*(m-mu)**2
    assert np.isclose(var,pair,atol=1e-10,rtol=1e-10) and np.isclose(var,within+between,atol=1e-10,rtol=1e-10)
    checks+=1
    return np.array([mu,np.sqrt(var),within,between])
def main(census,climate,extract,out):
    for p,h in zip([census,climate],PINS):
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
    with zipfile.ZipFile(census) as z:
        assert z.testzip() is None; n=pd.read_csv(z.open('source_observed_2456.csv')); a=pd.read_csv(z.open('panantarctic_595_site_inventory.csv'))
    with zipfile.ZipFile(climate) as z:
        assert z.testzip() is None; root='source_root/outputs/cmip6_projection_v1/'; m=pd.read_csv(z.open(root+'site_model_changes.csv')); g=pd.read_csv(z.open(root+'coastal_grid_support.csv'))
    assert (len(n),len(a),len(m),len(g))==(2456,595,21420,5355)
    assert not m.duplicated(['site_id','source_id','variable_id','experiment_id','period']).any() and m.complete_years.eq(20).all() and set(m.source_id)==set(MODELS) and set(m.variable_id)=={'siconc','sos','tas'}
    assert set(m.site_id)==set(a.site_id) and np.isfinite(m[FIELDS].to_numpy()).all() and np.allclose(m.seasonal_mean-m.baseline_1995_2014,m.change,rtol=0,atol=1e-9)
    m=m.merge(a[['site_id','latitude','longitude','source_region']],on='site_id',validate='many_to_one',suffixes=('','_atlas'))
    assert np.allclose(m.latitude,m.latitude_atlas,rtol=0,atol=1e-8) and np.allclose(m.longitude,m.longitude_atlas,rtol=0,atol=1e-8)
    marine=g[g.variable_id.isin(['siconc','sos'])]; assert marine.groupby('site_id').size().eq(6).all(); near=set(marine.groupby('site_id').distance_km.max().loc[lambda x:x<=50].index)
    rows=[]; support=[]
    for label,src,periods,expected in [('long',LONG,[(1993,2000),(2011,2020)],[(329851.5,583936),(166868,233149)]),('short',SHORT,[(2004,2010),(2013,2020)],[(344312.5,458299),(89957.5,100731)])]:
        w=pd.DataFrame([x.split(':') for x in src.split()],columns=['site_id','n0','n1']); w[['n0','n1']]=w[['n0','n1']].astype(float)
        for k,(lo,hi) in enumerate(periods):
            z=n[n.species.eq('ADPE')&n.season.between(lo,hi)&n.site_id.isin(w.site_id)].groupby('site_id').observed_nest_count.agg(['median','size']); assert z['size'].ge(2).all() and set(z.index)==set(w.site_id) and np.allclose(z['median'].sort_index(),w.set_index('site_id')[f'n{k}'].sort_index())
        for i,(sub,ww) in enumerate([('parent',w),('complete',w[~w.site_id.isin(EXCLUDED)])]):
            assert tuple(ww[['n0','n1']].sum())==expected[i]
            for mask,s in [('all',ww),('marine50',ww[ww.site_id.isin(near)])]:
                name=f'{label}_{sub}{len(ww)}_{mask}'; q=m.merge(s,on='site_id',validate='many_to_one'); assert len(q)==len(s)*36
                support.append(dict(cohort=name,n=len(s),regions=q.source_region.nunique(),n0=s.n0.sum(),n1=s.n1.sum(),site_ids=';'.join(sorted(s.site_id))))
                assert len(s)>=3 and q.source_region.nunique()>=2 and min(s.n0.sum(),s.n1.sum())>0
                for (exp,period,var,model),v in q.groupby(['experiment_id','period','variable_id','source_id']):
                    assert len(v)==len(s)
                    for field in FIELDS:
                        early=stats(v,field,'n0'); late=stats(v,field,'n1'); d=late-early; om={}
                        for reg in sorted(v.source_region.unique()):
                            vv=v[v.source_region!=reg]
                            if len(vv)>=2 and min(vv.n0.sum(),vv.n1.sum())>0: om[reg]=float(stats(vv,field,'n1')[1]-stats(vv,field,'n0')[1])
                        rows.append(dict(cohort=name,scenario=exp,period=period,variable=var,model=model,field=field,n=len(s),cells=v.grid_cell_id.nunique(),mean0=early[0],mean1=late[0],dmean=d[0],sd0=early[1],sd1=late[1],dsd=d[1],dwithin=d[2],dbetween=d[3],omit=json.dumps(om,sort_keys=True),omit_min=min(om.values()),omit_max=max(om.values()),omit_same=all(x*d[1]>0 for x in om.values())))
    f=pd.DataFrame(rows); assert len(f)==864
    summary=f.groupby(['cohort','scenario','period','variable','field']).agg(n=('n','first'),sd0=('sd0','mean'),sd1=('sd1','mean'),dsd=('dsd','mean'),negative=('dsd',lambda x:sum(x<0)),positive=('dsd',lambda x:sum(x>0)),min_dsd=('dsd','min'),max_dsd=('dsd','max'),omit_min=('omit_min','min'),omit_max=('omit_max','max'),omit_same=('omit_same','all'),dwithin=('dwithin','mean'),dbetween=('dbetween','mean')).reset_index(); assert len(summary)==288
    e=pd.read_csv(extract); assert len(e)==32
    err=[]
    for x in e.itertuples():
        v=f[(f.cohort==x.cohort)&(f.scenario==x.scenario)&(f.period==x.period)&(f.variable==x.variable)&(f.field=='change')].set_index('model'); assert len(v)==3
        err.extend([abs(v.mean0.mean()-x.early_weights),abs(v.mean1.mean()-x.late_weights),*[abs(v.loc[model,'dmean']-ref) for model,ref in zip(MODELS,[x.ACCESS_difference,x.BCC_difference,x.CESM2_difference])]])
    assert max(err)<1e-8
    out=Path(out); out.mkdir(exist_ok=True,parents=True); f.to_csv(out/'model_results.csv',index=False); summary.to_csv(out/'summary.csv',index=False); pd.DataFrame(support).to_csv(out/'support.csv',index=False)
    (out/'qa.json').write_text(json.dumps(dict(source_sha256=PINS,source_model_rows=len(m),support_rows=len(g),census_rows=len(n),moment_checks=checks,v8_values=len(err),max_v8_error=max(err),model_rows=len(f),summary_rows=len(summary),marine50_sites=len(near)),indent=2)+'\n')
if __name__=='__main__': main(*sys.argv[1:])
