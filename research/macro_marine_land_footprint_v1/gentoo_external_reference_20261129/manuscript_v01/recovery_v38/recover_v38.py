#!/usr/bin/env python3
"""Reconstruct the V38 primary panel from pinned old source archives; no new design."""
import argparse, hashlib, json, zipfile, io, datetime
from pathlib import Path
import numpy as np
import pandas as pd
import h5py
from scipy.stats import t
from pyproj import Geod

PINS={14328755565:'dfbbe281e50e7d802c43f69255c02878a4c49c14185804acb7e15048189af205',14539723210:'702ab3eeff9ed953c19a9e696492ba9bf5cddce204d40a9c7d9b1234d98f9f96',14680080746:'be0234fef11a11b5b19129c8a84db0ab90dbe80b7cd6a71a3e733e36eaa1e342',15314678792:'f30d99ee4ff2f774d43000a922f90809789888458c0b9af037bd3bcbc906a5db',15315721311:'f47a7fedeb60e625af80cfef332ca01252fead58a98cf79142dac8370ef92bce'}
KEYS=['site_id','season']; R='source_region';Y='predicted_d15N_season_day_equal';YA='author_R1000_delta15N_season_day_equal'; P='direct_DEEPAA_coastal_polynya_fraction'
BASE=['mean_doy_centered','mean_doy_sq','GLORYS_NovFeb_thetao_C','author_SIC_150km_NovFeb_center_approx_fraction','GLORYS_NovFeb_salinity','p10']
YEARS=list(range(2004,2011))+list(range(2013,2019)); MONTHS=[100*(y+(m!=12))+m for y in YEARS for m in (12,1,2)]

def open_sources(root):
    zs={}
    for id,h in PINS.items():
        p=root/f'github-actions-artifact-{id}.zip';assert hashlib.sha256(p.read_bytes()).hexdigest()==h,id
        z=zipfile.ZipFile(p);assert z.testzip() is None,id;zs[id]=z
    return zs

def reconstruct(zs):
    def csv(id,name):return pd.read_csv(zs[id].open(name),dtype={'site_id':str})
    iso=csv(14328755565,'matched_860_original_isotope_ocean_ice_site_seasons.csv')
    phy=csv(14539723210,'source_original_860_site_seasons_true_DEEPAA100km_no_optical_Y.csv')
    au=csv(14680080746,'old439_358_new_Y_method_sensitivity/original_860_same_source_old_single_vs_author_R1000_PLSR_optical_Y.csv')
    geo=csv(14539723210,'source_original_88_site_polynya_25km_100km_native_grid_geography.csv').query('radius_km==100')
    assert len(iso)==len(phy)==len(au)==860 and len(geo)==88
    assert not any(x.duplicated(KEYS).any() for x in [iso,phy,au]) and not geo.site_id.duplicated().any()
    ck=iso[KEYS+[R,Y,'n_source_pixels','n_observed_days']].merge(au,on=KEYS,validate='one_to_one',suffixes=('_i','_a'))
    for c in [R,'n_source_pixels','n_observed_days']:assert ck[c+'_i'].eq(ck[c+'_a']).all(),c
    assert np.allclose(ck[Y+'_i'],ck[Y+'_a'],atol=1e-12,rtol=0)
    d=iso.merge(phy[KEYS+[R,P]],on=KEYS,suffixes=('','_phy'),validate='one_to_one')
    assert len(d)==860 and d[R].eq(d[R+'_phy']).all()
    d=d[d[P].notna()].copy();assert (len(d),d.site_id.nunique(),d[R].nunique())==(439,85,11)
    assert sorted(d.season.unique())==list(range(2004,2011));d['p10']=10*d[P]
    d=d.merge(au[KEYS+[YA]],on=KEYS,validate='one_to_one')
    geo=geo[geo.site_id.isin(d.site_id)].sort_values('site_id');assert len(geo)==85
    assert d.merge(geo[['site_id',R]],on='site_id',suffixes=('','_geo'))[R].eq(d.merge(geo[['site_id',R]],on='site_id',suffixes=('','_geo'))[R+'_geo']).all()
    iz=zs[15315721311]; rec=json.loads(iz.read('receipts.json'));assert len(rec)==39
    ir={(a['year']*100+a['month']):a for a in rec};assert set(ir)==set(MONTHS)
    V=[];G=[];fingerprint=None
    for k in MONTHS:
        a=ir[k];b=iz.read('raw/'+a['file']);assert hashlib.sha256(b).hexdigest()==a['sha256']
        with h5py.File(io.BytesIO(b),'r') as f:
            assert f.attrs['product_version'].decode()=='3.1'
            dt=datetime.datetime(1978,1,1)+datetime.timedelta(seconds=float(f['time'][0]));assert dt.year*100+dt.month==k
            la=f['lat'][:].ravel();lo=f['lon'][:].ravel(); fp=hashlib.sha256(np.ascontiguousarray(np.column_stack([la,lo])).tobytes()).hexdigest()
            if fingerprint is None:fingerprint=fp;ilat=la;ilon=lo
            assert fingerprint==fp
            raw=f['ice_conc'][0].ravel();flag=f['status_flag'][0].ravel();sic=raw*float(f['ice_conc'].attrs['scale_factor'][0])
            valid=(raw!=int(f['ice_conc'].attrs['_FillValue'][0]))&(flag!=int(f['status_flag'].attrs['_FillValue'][0]))&((flag&3)==0)&(sic>=0)&(sic<=100)
            V.append(sic);G.append(valid)
    V=np.array(V);G=np.array(G);assert len(V)==39
    assert fingerprint==json.loads(iz.read('qa.json'))['native_grid_sha256']
    nz=zs[15314678792];vals=[]
    for name,pubmd5 in [('Monthly_NPP_DbPM_gap-filled.nc','6fa1cb97f95153e3438d2d100f30e633'),('Monthly_NPP_DbPM_Original.nc','b245f5f57da23935c75b07f0eb3a5ac5')]:
        b=nz.read(name);assert hashlib.md5(b).hexdigest()==pubmd5
        with h5py.File(io.BytesIO(b),'r') as f:
            tm=f['time'][:].astype(int);assert len(tm)==240 and len(set(tm))==240
            ni=[list(tm).index(k) for k in MONTHS];assert ni==sorted(ni)
            lon,lat=f['Longitude'][:],f['Latitude'][:];ll,aa=np.meshgrid(lon,lat)
            if vals:assert np.array_equal(nlon,ll.ravel()) and np.array_equal(nlat,aa.ravel())
            else:nlon=ll.ravel();nlat=aa.ravel()
            vals.append(f['NPP_DbPM'][ni,:,:].reshape(len(ni),-1))
    gap,orig=vals;wet=np.isfinite(gap)&(gap>0);nwet=wet.all(0);assert np.array_equal(nwet[nlat<-58],wet.any(0)[nlat<-58])
    gd=Geod(ellps='WGS84');ip=np.flatnonzero(np.isfinite(ilat)&np.isfinite(ilon)&(ilat<-58));npix=np.flatnonzero(nwet&(nlat<-58));area=np.cos(np.deg2rad(nlat))
    def nearby(ids,lo,la,lon,lat):
        _,_,dd=gd.inv(np.full(len(ids),lon),np.full(len(ids),lat),lo[ids],la[ids]);return ids[np.isfinite(dd)&(dd<=100000)]
    monthly=[];support=[]
    for r in geo.itertuples():
        i=nearby(ip,ilon,ilat,r.colony_lon,r.colony_lat);j=nearby(npix,nlon,nlat,r.colony_lon,r.colony_lat)
        ie=i[G.any(0)[i]];ia=i[G.all(0)[i]];support.append({'site_id':r.site_id,'ice_ever_n':len(ie),'ice_always_n':len(ia),'npp_n':len(j)})
        for k,m in enumerate(MONTHS):
            row={'site_id':r.site_id,'season':YEARS[k//3],'yyyymm':m,'npp_n':len(j)}
            for tag,ids in [('ever',ie),('always',ia)]:
                q=G[k,ids];row['ow_'+tag]=float(100-V[k,ids[q]].mean()) if len(ids)>=3 and q.mean()>=.8 else np.nan
            ok=np.isfinite(orig[k,j])&(orig[k,j]>0);row['original_n']=int(ok.sum());row['original_support']=float(area[j[ok]].sum()/area[j].sum()) if len(j) else np.nan
            row['gap_all']=float(np.average(gap[k,j],weights=area[j])) if len(j)>=3 else np.nan
            row['gap_shared']=float(np.average(gap[k,j[ok]],weights=area[j[ok]])) if ok.sum()>=3 and row['original_support']>=.5 else np.nan
            row['original']=float(np.average(orig[k,j[ok]],weights=area[j[ok]])) if ok.sum()>=3 and row['original_support']>=.5 else np.nan
            monthly.append(row)
    mo=pd.DataFrame(monthly);su=pd.DataFrame(support);assert len(mo)==85*39
    season=[]
    for key,g in mo.groupby(KEYS):
        assert len(g)==3
        row=dict(zip(KEYS,key));row['npp_n']=int(g.npp_n.iloc[0]);row['ow10']=float(g.ow_ever.mean()/10) if g.ow_ever.notna().all() else np.nan
        row['ow10_always']=float(g.ow_always.mean()/10) if g.ow_always.notna().all() else np.nan
        for n in ['gap_all','gap_shared','original']:
            row['log_'+n]=float(np.log(g[n].mean())) if g[n].notna().all() else np.nan
        season.append(row)
    d=d.merge(pd.DataFrame(season),on=KEYS,validate='one_to_one');assert len(d)==439
    return d,mo,su

def residual(d,cols):
    a=np.column_stack([pd.get_dummies(d.site_id,dtype=float),pd.get_dummies(d[R]+'__'+d.season.astype(str),dtype=float)])
    z=d[cols].to_numpy(float);return z-a@np.linalg.lstsq(a,z,rcond=1e-12)[0]

def solve(d,pred,outcome=Y):
    z=residual(d,[outcome]+pred);x=z[:,1:];s=np.linalg.norm(x,axis=0)
    return np.linalg.lstsq(x/s,z[:,0],rcond=1e-12)[0]/s

def evaluate(d,pred,outcome=Y):
    j=pred.index('p10');z=residual(d,pred);o=np.delete(z,j,axis=1);p=z[:,j]-o@np.linalg.lstsq(o,z[:,j],rcond=None)[0]
    regs=[r for r in sorted(d[R].unique()) if (p[d[R]==r]**2).sum()>1e-12];b=solve(d,pred,outcome)[j];loo=np.array([solve(d[d[R]!=r],pred,outcome)[j] for r in regs])
    se=np.sqrt((len(regs)-1)/len(regs)*sum((loo-b)**2));ci=b+np.array([-1,1])*t.ppf(.975,len(regs)-1)*se
    return dict(rows=len(d),sites=d.site_id.nunique(),informative_regions=len(regs),beta_per_10pp=float(b),lo=float(ci[0]),hi=float(ci[1]),residual_P_sd_pp=float(np.std(p)*10),largest_region_share=float(max((p[d[R]==r]**2).sum() for r in regs)/(p@p)),loo_min=float(loo.min()),loo_max=float(loo.max()))

def verify(d):
    a=d.dropna(subset=['ow10','log_gap_all']);assert len(a)==399 and a.site_id.nunique()==78, (len(a),a.site_id.nunique())
    shared=a.dropna(subset=['log_original','log_gap_shared']);strict=a[a.npp_n>=5]
    print('SUPPORT',len(d),len(a),len(shared),len(strict),flush=True)
    cases=[('all439','M_P',d,[x for x in BASE if x!='GLORYS_NovFeb_salinity'],Y,[-1.003109,-1.675350,-.330869]),('all439','M_SP',d,BASE,Y,[-.921609,-1.515075,-.328143]),('all439','M_SP+OW',d,BASE+['ow10'],Y,[-.785769,-1.471029,-.100508]),('NPP3','M_SP',a,BASE,Y,[-.963399,-1.514809,-.411990]),('NPP3','M_SP+OW',a,BASE+['ow10'],Y,[-.838145,-1.233207,-.443084]),('NPP3','M_SP+NPP',a,BASE+['log_gap_all'],Y,[-.995879,-1.654131,-.337626]),('NPP3','M_SP+OW+NPP',a,BASE+['ow10','log_gap_all'],Y,[-.832526,-1.316980,-.348071]),('NPP3','M_SP+OW+NPP_R1000',a,BASE+['ow10','log_gap_all'],YA,[-.854904,-1.336563,-.373245]),('NPP_shared','M_SP',shared,BASE,Y,[-.920636,-2.935706,1.094435]),('NPP_shared','M_SP+OW+NPP',shared,BASE+['ow10','log_gap_all'],Y,[-.733144,-2.425190,.958901]),('NPP_shared','M_SP+OW+original_NPP',shared,BASE+['ow10','log_original'],Y,[-.739529,-2.463910,.984853]),('NPP5','M_SP',strict,BASE,Y,[-.368003,-5.268812,4.532806]),('NPP5','M_SP+OW+NPP',strict,BASE+['ow10','log_gap_all'],Y,[-.132713,-5.482481,5.217054])]
    out=[]
    for cohort,model,dat,pred,y,expected in cases:
        v=evaluate(dat,pred,y);diff=max(abs(np.array([v['beta_per_10pp'],v['lo'],v['hi']])-expected));v.update(cohort=cohort,model=model,max_abs_delta_vs_rounded=float(diff),match=bool(diff<=2e-6));out.append(v);print(cohort,model,v,flush=True)
    alternative=evaluate(shared,BASE+['ow10','log_gap_shared'],Y)
    print('DIAGNOSTIC alternate shared-native-cell reconstructed NPP, not archived model',alternative,flush=True)
    return pd.DataFrame(out)

def main():
    p=argparse.ArgumentParser();p.add_argument('inputs',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    z=open_sources(a.inputs);d,m,s=reconstruct(z);d.to_csv(a.output/'v38_reconstructed_panel.csv',index=False);m.to_csv(a.output/'v38_monthly.csv',index=False);s.to_csv(a.output/'v38_support.csv',index=False);v=verify(d);v.to_csv(a.output/'v38_refits.csv',index=False)
    receipt={'status':'PASS_PRIMARY_AND_SENSITIVITY' if v.match.all() else 'MISMATCH_RETAINED','checks':len(v),'matches':int(v.match.sum()),'max_abs_delta_vs_rounded':float(v.max_abs_delta_vs_rounded.max()),'source_sha256':PINS,'limits':'Rebuilt derived panel from original pinned source artifacts, not byte recovery of missing V38 delivery ZIP, not new ecological replication.'}
    (a.output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
    assert v.match.all()
if __name__=='__main__':main()
