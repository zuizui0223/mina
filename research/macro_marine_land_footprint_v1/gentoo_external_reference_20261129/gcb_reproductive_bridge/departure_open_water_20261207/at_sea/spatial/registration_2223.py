"""Check Landsat's unverified local geometry against three independent Sentinel-2 terrain scenes."""
import numpy as np
import pandas as pd
import rasterio
from imagery_2223 import HERE,CACHE,CENTER,get,STAC,mask_land
from landsat_2223 import GRID
from crozier_images import s2 as previous_s2
from crozier_landsat_bounds import alignment,s2_land_reference

def main():
    candidates=pd.read_csv(HERE/'landsat_prior.csv')
    # Try every scene with >= 70% observable marine disk for at least one relevant trip;
    # strict full-disk visibility for the primary comparison remains 80%.
    scenes=candidates[candidates.clear_fraction>=.7].scene.unique()
    indices=slice(95,440)
    local=GRID*rasterio.Affine.translation(95,95)
    inland=mask_land(32759,local,(345,345),CENTER,-400)
    references={}
    for stamp in ['2018-12-19','2018-12-29','2019-01-04']:
        items=get(STAC,{'bbox':'169.19,-77.453,169.21,-77.447','datetime':stamp+'T00:00:00Z/'+stamp+'T23:59:59Z','collections':'sentinel-2-l2a','limit':200}).json()['features']
        items=[it for it in items if float(it['properties']['s2:processing_baseline'])<4]
        if not items:raise ValueError('Reference imagery unavailable')
        for it in items:
            if not (CACHE/(it['id']+'-SCL-515.npy')).exists() or not (CACHE/(it['id']+'-B04-515.npy')).exists():
                previous_s2(it)
        references[stamp]=s2_land_reference(items,local,32759)
    rows=[]
    for scene in scenes:
        with np.load(CACHE/(scene+'-535-atsea.npz')) as z:
            red=z['red'][indices,indices]
        for stamp,ref in references.items():
            hits=alignment(red,ref,inland)
            dist=[30*np.hypot(dr,dc) for _,_,score,dr,dc in hits]
            rows.append(dict(scene=scene,reference_date=stamp,independent_blocks=len(hits),
                        median_shift_m=np.median(dist) if dist else np.nan,
                        q90_shift_m=np.quantile(dist,.9) if dist else np.nan))
    df=pd.DataFrame(rows)
    df.to_csv(HERE/'terrain_checks.csv',index=False,float_format='%.5f')

if __name__=='__main__':
    main()
