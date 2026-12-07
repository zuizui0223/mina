"""Diagnostic against three 2018/19 Sentinel-2 terrain images for older sunny Landsat scenes."""
import numpy as np
import pandas as pd
from landsat import CACHE,HERE,STAC,get,mask_land
from crozier_images import CENT
from crozier_landsat_bounds import s2_land_reference,alignment,native

def items(year,collection):
    return get(STAC,{'bbox':'169.19,-77.453,169.21,-77.447','datetime':f'{year}-12-19T00:00:00Z/{year+1}-01-15T23:59:59Z',
                     'collections':collection,'limit':200}).json()['features']

if __name__=='__main__':
    import sys
    years=[int(v) for v in sys.argv[1:]] or [2016,2017]
    references=items(2018,'sentinel-2-l2a')
    scene_rows=[];block_rows=[]
    for year in years:
        table=pd.read_csv(HERE/f'crozier_landsat_bounds_{year}.csv').set_index('scene')
        images=items(year,'landsat-c2-l2')
        _,grid,crs=native(images[0],'red',345)
        refs={date:s2_land_reference([i for i in references if i['properties']['datetime'].startswith(date)],grid,crs)
              for date in ['2018-12-19','2018-12-29','2019-01-04']}
        inland=mask_land(crs,grid,(345,345),CENT,-400)
        for it in images:
            ident=it['id'];prior=table.loc[ident]
            if prior.registration_ok or not np.isfinite(prior.upper_m):
                continue
            red,tr,sc=native(it,'red',345);qa,_,_=native(it,'qa_pixel',345);sat,_,_=native(it,'qa_radsat',345)
            assert tr==grid and sc==crs
            data=np.where(((qa&31)==0)&(sat==0)&(red>0),red*.0000275-.2,np.nan)
            q=[]
            for date,ref in refs.items():
                hits=alignment(data,ref,inland)
                for r,c,score,dr,dc in hits:
                    block_rows.append((ident,date,r,c,score,dr,dc))
                if len(hits)>=4:
                    shifts=[np.hypot(dr,dc)*30 for _,_,_,dr,dc in hits]
                    q.append(np.median(shifts)<=60 and np.quantile(shifts,.90)<=90)
            scene_rows.append((year,ident,len(q),len(q)>=2 and all(q)))
    pd.DataFrame(scene_rows,columns=['season','scene','supported_references','static_registration_ok']).to_csv(
        HERE/'crozier_static_registration.csv',index=False)
    pd.DataFrame(block_rows,columns=['scene','reference','r','c','correlation','dr','dc']).to_csv(
        HERE/'crozier_static_landmarks.csv',index=False,float_format='%.4f')
