"""Support-gated 27-GCM DJF tile analogue extension; no nearest-tile substitution."""
import sys,hashlib,zipfile,json
from pathlib import Path
import numpy as np,pandas as pd
from pyproj import Transformer
from analyze import PINS, stats
FRAME='13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060'
OFF='eb22da2d78e647643da4df4c21a451ccfe5061a4a347587f98e36aca9731c44a'
def check(path,pin):
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==pin

def main(census,frame,off,support_path,out):
    for p,h in [(census,PINS[0]),(frame,FRAME),(off,OFF)]:check(p,h)
    with zipfile.ZipFile(census) as z:
        a=pd.read_csv(z.open('panantarctic_595_site_inventory.csv')); n=pd.read_csv(z.open('source_observed_2456.csv'))
    with zipfile.ZipFile(frame) as z:
        assert z.testzip() is None
        tiles=pd.read_csv(z.open('site_tiles.csv')); coast=pd.read_csv(z.open('opportunity_tiles.csv')).query('band_km==5')
    assert len(tiles)==594 and tiles.site_id.is_unique and len(coast)==1722 and coast.tile.is_unique
    support=pd.read_csv(support_path); assert len(support)==8
    ids=set(';'.join(support.site_ids).split(';')); a=a[a.site_id.isin(ids)].merge(tiles[['site_id','tile']],on='site_id',validate='one_to_one')
    x,y=Transformer.from_crs(4326,3031,always_xy=True).transform(a.longitude.to_numpy(),a.latitude.to_numpy()); predicted=np.floor((3500000-y)/10000).astype(int)*700+np.floor((x+3500000)/10000).astype(int)
    assert len(a)==len(ids)==24 and np.array_equal(predicted,a.tile)
    gates=[];results=[]
    with zipfile.ZipFile(off) as z:
        assert z.testzip() is None
        for l in z.read('SHA256SUMS').decode().splitlines():
            h,p=l.split();assert hashlib.sha256(z.read(p.removeprefix('./'))).hexdigest()==h
        for cutoff in [100,75,50]:
            sup=pd.read_csv(z.open(f'mapping-{cutoff}/common_tile_support.csv')); assert sup.tile.is_unique
            ok=set(sup.loc[sup.eligible,'tile']); d=pd.read_csv(z.open(f'mapping-{cutoff}/common_tile_accessibility.csv'))
            assert set(d.tile)==ok and d.model.nunique()==27 and d.institution.nunique()==16 and d.groupby('model').institution.nunique().eq(1).all()
            keys=['tile','model','scenario','period','multiplier'];assert not d.duplicated(keys).any() and d.groupby('tile').size().eq(405).all()
            metrics=['local','extension_100_150','extension_150_300','none300']; assert np.isfinite(d[metrics]).all().all() and np.allclose(d[metrics].sum(axis=1),1) and d[metrics].ge(0).all().all()
            for r in support.itertuples():
                q=a[a.site_id.isin(r.site_ids.split(';'))][['site_id','tile','source_region']].copy(); assert len(q)==r.n
                periods=[(1993,2000),(2011,2020)] if r.cohort.startswith('long') else [(2004,2010),(2013,2020)]
                for k,(lo,hi) in enumerate(periods):
                    v=n[n.species.eq('ADPE')&n.season.between(lo,hi)&n.site_id.isin(q.site_id)].groupby('site_id').observed_nest_count.agg(['median','size']);assert v['size'].ge(2).all() and len(v)==r.n
                    q[f'n{k}']=q.site_id.map(v['median'])
                assert np.isclose(q.n0.sum(),r.n0) and np.isclose(q.n1.sum(),r.n1)
                good=q.tile.isin(ok); passed=good.all() and q.tile.nunique()>=3 and q.source_region.nunique()>=2 and min(q.n0.sum(),q.n1.sum())>0
                gates.append(dict(cohort=r.cohort,cutoff=cutoff,sites=len(q),eligible=int(good.sum()),unique_eligible_tiles=q.loc[good,'tile'].nunique(),missing=';'.join(sorted(q.loc[~good,'site_id'])),passed=bool(passed)))
                if not passed:continue
                v=d[d.tile.isin(q.tile)].merge(q,on='tile',validate='many_to_many'); assert len(v)==len(q)*405
                for keys,g in v.groupby(['model','institution','scenario','period','multiplier']):
                    assert len(g)==len(q)
                    for metric in ['none300','local']:
                        g=g.copy();g[metric]*=100
                        u=stats(g,metric,'n0');w=stats(g,metric,'n1');delta=w-u
                        omit=[]
                        for reg in g.source_region.unique():
                            t=g[g.source_region!=reg]
                            if t.tile.nunique()>=2 and min(t.n0.sum(),t.n1.sum())>0:omit.append(float(stats(t,metric,'n1')[1]-stats(t,metric,'n0')[1]))
                        results.append(dict(cohort=r.cohort,cutoff=cutoff,model=keys[0],institution=keys[1],scenario=keys[2],period=keys[3],multiplier=keys[4],metric=metric,mean0=u[0],mean1=w[0],dmean=delta[0],sd0=u[1],sd1=w[1],dsd=delta[1],omit_min=min(omit) if omit else None,omit_max=max(omit) if omit else None,omit_same=bool(omit) and all(x*delta[1]>0 for x in omit)))
    gates=pd.DataFrame(gates); f=pd.DataFrame(results); assert len(gates)==24 and len(f)==int(gates.passed.sum())*810
    group=['cohort','cutoff','scenario','period','multiplier','metric']; summ=f.groupby(group).agg(mean0=('mean0','mean'),mean1=('mean1','mean'),dmean=('dmean','mean'),sd0=('sd0','mean'),sd1=('sd1','mean'),dsd=('dsd','mean'),positive_mean=('dmean',lambda x:sum(x>1e-9)),negative_mean=('dmean',lambda x:sum(x<-1e-9)),positive_sd=('dsd',lambda x:sum(x>1e-9)),negative_sd=('dsd',lambda x:sum(x<-1e-9)),omit_min=('omit_min','min'),omit_max=('omit_max','max'),omit_same=('omit_same','all')).reset_index()
    inst=f.groupby(group+['institution'])[['dmean','dsd']].mean().groupby(group).mean().rename(columns={'dmean':'institution_dmean','dsd':'institution_dsd'}).reset_index(); summ=summ.merge(inst,on=group,validate='one_to_one')
    out=Path(out);gates.to_csv(out/'offshore_support.csv',index=False);f.to_csv(out/'offshore_model_results.csv',index=False);summ.to_csv(out/'offshore_summary.csv',index=False)
if __name__=='__main__':main(*sys.argv[1:])
