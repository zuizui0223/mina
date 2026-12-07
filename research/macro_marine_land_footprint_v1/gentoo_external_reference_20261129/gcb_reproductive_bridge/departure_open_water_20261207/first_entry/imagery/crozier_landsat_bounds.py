"""Censored Landsat distances and independent relative alignment check over mapped terrain."""
import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject
from rasterio.enums import Resampling
from pyproj import Transformer
from scipy.ndimage import label
from landsat import CACHE, HERE, STAC, GEOD, mask_land, get
from crozier_images import CENT, PARAMS, SEASON, SUFFIX

def native(items,key,folder_shape):
    ident=items['id'];crs=items['properties']['proj:epsg']
    t=items['properties'].get('proj:transform') if folder_shape==345 else items['assets']['SCL']['proj:transform']
    tr=rasterio.Affine(*t[:6]);x,y=Transformer.from_crs(4326,crs,always_xy=True).transform(*CENT)
    col,row=(~tr)*(x,y);h=folder_shape//2
    outtr=tr*rasterio.Affine.translation(int(col)-h,int(row)-h)
    return np.load(CACHE/f'{ident}-{key}-{folder_shape}.npy'),outtr,crs

def s2_land_reference(items,grid,crs):
    refs=[]
    for it in items:
        a,tr,scrs=native(it,'B04',515)
        scl,_,_=native(it,'SCL',515)
        red=np.where(np.isin(scl,[4,5,11]) & (a>0),a.astype('float32')/1e4,-9999)
        dst=np.full((345,345),-9999,dtype='float32')
        reproject(red,dst,src_transform=tr,src_crs=scrs,dst_transform=grid,dst_crs=crs,
                  src_nodata=-9999,dst_nodata=-9999,resampling=Resampling.bilinear)
        refs.append(dst)
    stack=np.array(refs)
    return np.divide(np.where(stack!=-9999,stack,0).sum(axis=0),(stack!=-9999).sum(axis=0),
                     out=np.full(stack.shape[1:],np.nan),where=(stack!=-9999).any(axis=0))

def alignment(red,ref,inland):
    # 990-m disjoint terrain blocks. Keep well-textured areas with comparable pixels over all candidate offsets.
    red=np.where(inland,red,np.nan)
    ref=np.where(inland,ref,np.nan)
    hits=[]
    for r in range(12,300,33):
        for c in range(12,300,33):
            t=ref[r:r+33,c:c+33]
            if np.isfinite(t).sum()<650 or np.nanstd(t)<.05:
                continue
            scores=[]
            for dr in range(-8,9):
                for dc in range(-8,9):
                    src=red[r+dr:r+dr+33,c+dc:c+dc+33]
                    keep=np.isfinite(t)&np.isfinite(src)
                    if keep.sum()<600 or np.std(src[keep])<.05:
                        continue
                    yy=src[keep];xx=t[keep];xx=xx-xx.mean();yy=yy-yy.mean()
                    scores.append((float((xx*yy).sum()/np.sqrt((xx*xx).sum()*(yy*yy).sum())),dr,dc))
            if not scores:
                continue
            best=max(scores)
            other=max([s[0] for s in scores if max(abs(s[1]-best[1]),abs(s[2]-best[2]))>=3],default=1)
            if best[0]>=.65 and best[0]-other>=.035 and max(abs(best[1]),abs(best[2]))<8:
                hits.append((r,c,*best))
    return hits

if __name__=='__main__':
    def items(c):
        return get(STAC,{**PARAMS,'collections':c}).json()['features']
    si=items('sentinel-2-l2a');li=items('landsat-c2-l2')
    l=li[0]
    _,grid,crs=native(l,'red',345)
    rr,cc=np.indices((345,345));xx,yy=grid*(cc+.5,rr+.5)
    lon,lat=Transformer.from_crs(crs,4326,always_xy=True).transform(xx,yy)
    d=GEOD.inv(np.full_like(lon,CENT[0]),np.full_like(lat,CENT[1]),lon,lat)[2]
    ocean=(d<=5000)&~mask_land(crs,grid,d.shape,CENT,90)
    inland=mask_land(crs,grid,d.shape,CENT,-400)
    # Three independent, relatively clear Sentinel-2 reference dates excluding the test Landsat day.
    dates=['2018-12-19','2018-12-29','2019-01-04']
    if SEASON!=2018:
        metrics=pd.read_csv(HERE/f'crozier_local_scenes{SUFFIX}.csv')
        s2_metrics=metrics[metrics.sensor=='Sentinel-2']
        dates=list(s2_metrics.groupby(s2_metrics.time_utc.str[:10]).clear_fraction.max()
                   .nlargest(4).index)
    refs={date:s2_land_reference([i for i in si if i['properties']['datetime'].startswith(date)],grid,crs)
          for date in dates}
    bounds=[];control=[]
    for it in li:
        qa,tr,sc=native(it,'qa_pixel',345);rad,_,_=native(it,'qa_radsat',345)
        red,_,_=native(it,'red',345);nir,_,_=native(it,'nir08',345)
        if sc!=crs or tr!=grid:
            raise ValueError('Crozier local Landsat grids differ')
        refl=red*.0000275-.2;nr=nir*.0000275-.2
        clear=((qa&31)==0)&(rad==0)&(red>0)&(nir>0)
        water=ocean&clear&((qa&128)!=0)&((qa&32)==0)&(refl<.12)&(nr<.08)
        ice=ocean&clear&((qa&32)!=0)&(refl>.12)&(nr>.08)
        objects,_=label(water,structure=np.ones((3,3),int))
        large=np.bincount(objects.ravel())>=9;large[0]=False
        patch=large[objects]
        edge=patch&np.isin(objects,np.unique(objects[patch&(d>=4800)]))
        hits_by_ref=[]
        if patch.any() or ice.sum()>.8*ocean.sum():
            for date,ref in refs.items():
                if abs((pd.Timestamp(it['properties']['datetime'][:10])-pd.Timestamp(date)).days)>12:
                    continue
                hits=alignment(np.where(clear,refl,np.nan),ref,inland)
                for r,c,score,dr,dc in hits:
                    control.append((it['id'],date,r,c,score,dr,dc))
                if len(hits)>=4:
                    shifts=[30*np.hypot(h[3],h[4]) for h in hits]
                    hits_by_ref.append(np.median(shifts)<=60 and np.quantile(shifts,.9)<=90)
        registration_ok=bool(hits_by_ref) and all(hits_by_ref)
        bounds.append(dict(scene=it['id'],timestamp=it['properties']['datetime'],lower_m=d[ocean&~ice].min() if (ocean&~ice).any() else 5000,
                           upper_m=d[patch].min() if patch.any() else np.nan,edge_upper_m=d[edge].min() if edge.any() else np.nan,
                           registered_refs=len(hits_by_ref),registration_ok=registration_ok))
    pd.DataFrame(control,columns=['scene','reference_day','r','c','correlation','dr','dc']).to_csv(HERE/f'crozier_registration{SUFFIX}.csv',index=False,float_format='%.5f')
    pd.DataFrame(bounds).sort_values('timestamp').to_csv(HERE/f'crozier_landsat_bounds{SUFFIX}.csv',index=False,float_format='%.4f')
