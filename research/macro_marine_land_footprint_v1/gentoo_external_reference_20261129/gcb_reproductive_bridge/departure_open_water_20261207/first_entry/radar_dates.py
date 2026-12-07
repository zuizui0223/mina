"""Inspect calibrated HH at the two Sentinel-1 passes preceding recent Signy exits."""
import argparse
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window
from affine import Affine
from pyproj import Transformer
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import label, median_filter
from imagery.landsat import MAIN, catalog, get, mask_land, SIGN

def sample(item, cache):
    # No open-water labels are inferred from HH alone.
    root=cache/item['id']
    root.mkdir(exist_ok=True,parents=True)
    def url(key):
        return get(SIGN,{'href':item['assets'][key]['href']}).json()['href']
    def xml(key):
        path=root/(key+'.xml')
        if not path.exists():
            path.write_bytes(get(url(key)).content)
        return ET.parse(path).getroot()
    annotation=xml('schema-product-hh')
    pts=annotation.findall('.//geolocationGridPoint')
    def arr(key):return np.array([float(pt.findtext(key)) for pt in pts])
    pro=Transformer.from_crs(4326,32723,always_xy=True)
    gx,gy=pro.transform(arr('longitude'),arr('latitude'))
    cx,cy=pro.transform(*MAIN)
    step=100
    affine=Affine(step,0,cx-5050,0,-step,cy+5050)
    row,col=np.indices((101,101))
    x,y=affine*(col+.5,row+.5)
    xy=np.column_stack([gx,gy])
    pixel=np.rint(LinearNDInterpolator(xy,arr('pixel'))(x,y)).astype(int)
    line=np.rint(LinearNDInterpolator(xy,arr('line'))(x,y)).astype(int)
    def lookup(xml_root,tag,val):
        records=xml_root.findall('.//'+tag)
        lines=np.array([float(v.findtext('line')) for v in records])
        idx=np.clip(np.searchsorted(lines,line,side='right')-1,0,len(lines)-2)
        w=np.clip((line-lines[idx])/(lines[idx+1]-lines[idx]),0,1)
        out=np.zeros(line.shape)
        for off,weights in [(0,1-w),(1,w)]:
            for k in np.unique(idx+off):
                v=records[k];choose=idx+off==k
                xp=np.fromstring(v.findtext('pixel'),sep=' ')
                fp=np.fromstring(v.findtext(val),sep=' ')
                out[choose]+=weights[choose]*np.interp(pixel[choose],xp,fp)
        return out
    sigma=lookup(xml('schema-calibration-hh'),'calibrationVector','sigmaNought')
    noise_xml=xml('schema-noise-hh')
    noise_tag='noiseVector' if noise_xml.findall('.//noiseVector') else 'noiseRangeVector'
    noise_name='noiseLut' if noise_tag=='noiseVector' else 'noiseRangeLut'
    applied=annotation.findtext('.//thermalNoiseCorrectionPerformed','false').lower()=='true'
    noise=0 if applied else lookup(noise_xml,noise_tag,noise_name)
    crop=root/'input.npy'
    if not crop.exists():
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY=3):
            with rasterio.open('/vsicurl/'+url('hh')) as ds:
                win=Window(int(pixel.min()),int(line.min()),int(np.ptp(pixel))+1,int(np.ptp(line))+1)
                a=ds.read(1,window=win)
                np.save(crop,a)
    a=np.load(crop)
    dn=a[line-line.min(),pixel-pixel.min()].astype(float)
    # Medians over 3 x 3 points on the 100 m working grid damp speckle.
    power=(dn**2-noise)/sigma**2
    db=10*np.log10(np.maximum(1e-10,median_filter(power,size=3)))
    distance=np.hypot(x-cx,y-cy)
    sea=(distance<=5000)&~mask_land(32723,affine,dn.shape,MAIN,200)
    valid=sea&(dn>0)
    result=dict(scene=item['id'],start=item['properties']['start_datetime'],end=item['properties']['end_datetime'],
                pol='HH',spacing_m=item['properties']['sar:pixel_spacing_range'],
                pixels=int(valid.sum()),dark_proxy_only=True,noise_already_corrected=applied,
                crop_sha256=hashlib.sha256(crop.read_bytes()).hexdigest())
    for threshold in [-16,-18,-20]:
        labs,n=label(valid&(db<=threshold),np.ones((3,3)))
        areas=np.bincount(labs.ravel())
        chosen=(labs>0)&(areas[labs]>=10)
        result['nearest_dark_m_at_'+str(abs(threshold))]=float(distance[chosen].min()) if chosen.any() else np.nan
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('cache',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    # Same GRDM resolution and polarization on each day; omit duplicate GRDH pass.
    items=[s for s in catalog(2015,'sentinel-1-grd') if s['id'].startswith('S1A_EW_GRDM') and
           s['properties']['datetime'][:10] in ('2016-01-16','2016-01-18')]
    assert len(items)==2
    pd.DataFrame([sample(s,a.cache) for s in items]).to_csv(a.output,index=False,float_format='%.3f')
