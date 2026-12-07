"""Cross-check fixed radar darkness against actual quality-screened optical pixels."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer
from rasterio.windows import Window, transform as win_transform
from affine import Affine
from scipy.ndimage import label

from radar import CENT, CRS, HERE, R, THRESHOLDS, X, Y, ocean
from landsat import GEOD, mask_land, STAC, get


def optical_mask(item,cache):
    props=item['properties']
    scene=item['id']
    crs=props['proj:epsg']
    to_crs=Transformer.from_crs(4326,crs,always_xy=True)
    centre=to_crs.transform(*CENT)
    s2=item['collection']=='sentinel-2-l2a'
    pixels=515 if s2 else 345
    affine=Affine(*(item['assets']['SCL'] if s2 else props)['proj:transform'][:6])
    c,r=(~affine)*centre
    window=Window(int(c)-pixels//2,int(r)-pixels//2,pixels,pixels)
    grid=win_transform(window,affine)
    rr,cc=np.indices((pixels,pixels))
    xx,yy=grid*(cc+.5,rr+.5)
    lon,lat=Transformer.from_crs(crs,4326,always_xy=True).transform(xx,yy)
    distance=GEOD.inv(np.full_like(lon,CENT[0]),np.full_like(lat,CENT[1]),lon,lat)[2]
    allowed=(distance<=5000)&~mask_land(crs,grid,distance.shape,CENT,90)
    def load(key):return np.load(cache/f'{scene}-{key}-{pixels}.npy')
    if s2:
        scl,red,nir=[load(k) for k in ('SCL','B04','B08')]
        clear=allowed & np.isin(scl,[4,5,6,11]) & (red>0) & (nir>0)
        water=clear & (scl==6) & (red<1200) & (nir<800)
    else:
        qa,rad,red,nir=[load(k) for k in ('qa_pixel','qa_radsat','red','nir08')]
        clear=allowed & ((qa&31)==0) & (rad==0) & (red>0) & (nir>0)
        water=clear & ((qa&128)!=0) & ((qa&32)==0) & (red*.0000275-.2<.12) & (nir*.0000275-.2<.08)
    lab,_=label(water,np.ones((3,3)))
    sizes=np.bincount(lab.ravel())
    coherent=(lab>0)&(sizes[lab]>=(21 if s2 else 9))
    xc,yc=Transformer.from_crs(CRS,crs,always_xy=True).transform(X,Y)
    cs,rs=(~grid)*(xc,yc)
    cs,rs=np.floor(cs).astype(int),np.floor(rs).astype(int)
    on=(rs>=0)&(cs>=0)&(rs<pixels)&(cs<pixels)
    a=np.zeros(R.shape,dtype=bool)
    b=a.copy()
    a[on]=clear[rs[on],cs[on]]
    b[on]=coherent[rs[on],cs[on]]
    return a,b,int(clear.sum()),int(coherent.sum())

def compare(args):
    optical=pd.read_csv(args.optical)
    # Complete-disk optical observations define the primary validation. Where
    # these fail, compare surviving clear optical pixels as a separate diagnostic.
    optical=optical.loc[optical.geometry_ok & (optical.clear_sea_pixels>0)].copy()
    optical=optical.sort_values(['time_utc','clear_fraction','near_clear_fraction','scene'],ascending=[True,False,False,True])
    optical=optical.drop_duplicates(['sensor','time_utc'])
    radar=pd.read_csv(args.radar).sort_values('time_utc')
    radar['time']=pd.to_datetime(radar.time_utc,utc=True,format='ISO8601')
    items={}
    for name in ('landsat-c2-l2','sentinel-2-l2a'):
        catalog_file=args.opt_cache/f'crozier-{args.season}-{name}.json'
        if args.season==2018 and not catalog_file.exists():
            catalog_file=args.opt_cache/f'crozier-{name}.json'
        if not catalog_file.exists():
            period=f'{args.season}-12-19T00:00:00Z/{args.season+1}-01-15T23:59:59Z'
            payload=get(STAC,{'collections':name,'bbox':'169.19,-77.453,169.21,-77.447',
                              'datetime':period,'limit':200}).json()
            assert not any(l['rel']=='next' for l in payload['links'])
            catalog_file.write_text(json.dumps(payload),encoding='utf8')
        payload=json.loads(catalog_file.read_bytes())
        for it in payload['features'] if isinstance(payload,dict) else payload:
            items[it['id']]=it
    rows=[]
    for opt in optical.itertuples():
        delta=(radar.time-pd.Timestamp(opt.time_utc)).abs().dt.total_seconds()/3600
        candidates=radar[delta<=12]
        if candidates.empty:
            continue
        clear,water,cnt,wcnt=optical_mask(items[opt.scene],args.opt_cache)
        assert cnt==opt.clear_sea_pixels and wcnt==opt.coherent_water_pixels
        for j,rad in candidates.iterrows():
            arrays=np.load(args.sar_cache/rad.scene/'measurement.npz')
            overlap=clear&arrays['valid']&ocean()
            for name in THRESHOLDS:
                dark=arrays[name]
                w=int((overlap&water).sum())
                n=int((overlap&~water).sum())
                tp=int((overlap&water&dark).sum())
                fp=int((overlap&~water&dark).sum())
                matched_w=overlap&water
                matched_d=overlap&dark
                od=R[matched_w].min() if matched_w.any() else np.nan
                rd=R[matched_d].min() if matched_d.any() else np.nan
                rows.append(dict(tier=name,optical=opt.scene,optical_time=opt.time_utc,optical_status=opt.status,
                                 radar=rad.scene,radar_time=rad.time_utc,hours_apart=delta[j],
                                 closest_to_optical=(delta[j]==delta.min()),optical_water=w,optical_other=n,
                                 true_positive=tp,false_positive=fp,sensitivity=tp/w if w else np.nan,
                                 specificity=(n-fp)/n if n else np.nan,common_nearest_optical_water_m=od,
                                 common_nearest_radar_dark_m=rd))
    columns=['tier','optical','optical_time','optical_status','radar','radar_time','hours_apart','closest_to_optical',
             'optical_water','optical_other','true_positive','false_positive','sensitivity','specificity',
             'common_nearest_optical_water_m','common_nearest_radar_dark_m']
    pd.DataFrame(rows,columns=columns).to_csv(args.output,index=False,float_format='%.6f')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('optical','radar','opt_cache','sar_cache','output'):
        p.add_argument(arg,type=Path)
    p.add_argument('--season',type=int,default=2018)
    compare(p.parse_args())
