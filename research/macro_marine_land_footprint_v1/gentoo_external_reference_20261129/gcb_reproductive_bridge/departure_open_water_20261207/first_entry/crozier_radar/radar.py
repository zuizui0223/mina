"""Classify coherent low-backscatter patches in Crozier EW GRDM HH/HV imagery."""
import argparse
import hashlib
import json
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from pyproj import Transformer
from rasterio.windows import Window
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import label, median_filter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'imagery'))
from landsat import get, mask_land, STAC

HERE = Path(__file__).resolve().parent
CENT=(169.2,-77.45)
CRS=32759
BOUNDS='168.98,-77.50,169.43,-77.39'
PERIOD='2018-12-20T00:00:00Z/2019-01-15T23:59:59Z'
THRESHOLDS={'loose':(-16,-23),'main':(-18,-25),'strict':(-20,-27)}
PROJ=Transformer.from_crs(4326,CRS,always_xy=True)
CX,CY=PROJ.transform(*CENT)
AFF=Affine(100,0,CX-5050,0,-100,CY+5050)
RR,CC=np.indices((101,101))
X,Y=AFF*(CC+.5,RR+.5)
R=np.hypot(X-CX,Y-CY)
@lru_cache(maxsize=1)
def ocean():
    return (R<=5000)&~mask_land(CRS,AFF,R.shape,CENT,200)

@lru_cache(maxsize=1)
def token():
    endpoint='https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel1euwest/s1-grd'
    return get(endpoint,{'cachebust':str(time.time())}).json()['token']

def lookup(root,tag,var,line,col):
    records=root.findall('.//'+tag)
    lines=np.array([float(v.findtext('line')) for v in records])
    j=np.clip(np.searchsorted(lines,line,side='right')-1,0,len(lines)-2)
    weight=np.clip((line-lines[j])/(lines[j+1]-lines[j]),0,1)
    result=np.zeros(line.shape)
    for offset,w in [(0,1-weight),(1,weight)]:
        for k in np.unique(j+offset):
            subset=(j+offset==k)
            xs=np.fromstring(records[k].findtext('pixel'),sep=' ')
            vals=np.fromstring(records[k].findtext(var),sep=' ')
            result[subset]+=w[subset]*np.interp(col[subset],xs,vals)
    return result

def azimuth(root,line,col):
    records=root.findall('.//noiseAzimuthVector')
    if not records:
        return np.ones(line.shape)
    output=np.full(line.shape,np.nan)
    for v in records:
        bounded=((line>=int(v.findtext('firstAzimuthLine'))) & (line<=int(v.findtext('lastAzimuthLine'))) &
                 (col>=int(v.findtext('firstRangeSample'))) & (col<=int(v.findtext('lastRangeSample'))))
        if not np.any(bounded):
            continue
        xp=np.fromstring(v.findtext('line'),sep=' ')
        ys=np.fromstring(v.findtext('noiseAzimuthLut'),sep=' ')
        output[bounded]=np.interp(line[bounded],xp,ys)
    return output

def process(item,cache):
    scene=item['id']
    folder=cache/scene
    folder.mkdir(exist_ok=True)
    def href(key):
        return item['assets'][key]['href']+'?'+token()
    def xml(key):
        path=folder/(key+'.xml')
        if not path.exists():
            path.write_bytes(get(href(key)).content)
        return ET.parse(path).getroot()
    ann=xml('schema-product-hh')
    pts=ann.findall('.//geolocationGridPoint')
    def values(name):
        return np.array([float(v.findtext(name)) for v in pts])
    xy=np.column_stack(PROJ.transform(values('longitude'),values('latitude')))
    pred_row=LinearNDInterpolator(xy,values('line'))(X,Y)
    pred_col=LinearNDInterpolator(xy,values('pixel'))(X,Y)
    inside=np.isfinite(pred_row)&np.isfinite(pred_col)
    if not inside.any():
        raise ValueError(scene+' has no area of interest')
    line=np.rint(np.where(inside,pred_row,np.nanmedian(pred_row))).astype(int)
    col=np.rint(np.where(inside,pred_col,np.nanmedian(pred_col))).astype(int)
    row=dict(scene=scene,time_utc=item['properties']['datetime'],start_utc=item['properties']['start_datetime'],
             end_utc=item['properties']['end_datetime'],nominal_spacing_m=item['properties']['sar:pixel_spacing_range'],
             reported_range_resolution_m=item['properties']['sar:resolution_range'],
             reported_azimuth_resolution_m=item['properties']['sar:resolution_azimuth'],
             polarizations=','.join(item['properties']['sar:polarizations']),ocean_cells=int(ocean().sum()))
    powers={}
    for band in ('hh','hv'):
        ann_band=ann if band=='hh' else xml('schema-product-hv')
        applied=ann_band.findtext('.//thermalNoiseCorrectionPerformed','false').lower()=='true'
        sigma=lookup(xml('schema-calibration-'+band),'calibrationVector','sigmaNought',line,col)
        noise=0.
        if not applied:
            nr=xml('schema-noise-'+band)
            if nr.findall('.//noiseRangeVector'):
                noise=lookup(nr,'noiseRangeVector','noiseRangeLut',line,col)*azimuth(nr,line,col)
            else:
                noise=lookup(nr,'noiseVector','noiseLut',line,col)
        path=folder/('dn-'+band+'.npy')
        if not path.exists():
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='40',GDAL_HTTP_MAX_RETRY='3'):
                with rasterio.open('/vsicurl/'+href(band)) as ds:
                    win=Window(col.min(),line.min(),np.ptp(col)+1,np.ptp(line)+1)
                    raw=ds.read(1,window=win)
            np.save(path,raw)
        subset=np.load(path)
        dn=subset[line-line.min(),col-col.min()].astype(float)
        good=inside&(dn>0)&np.isfinite(noise)&(sigma>0)
        p=(dn**2-noise)/(sigma**2)
        # Require all nine neighbours to be valid measurements before taking median.
        from scipy.ndimage import minimum_filter
        med=median_filter(np.where(good,p,0),size=3)
        valid=(minimum_filter(good.astype('uint8'),size=3)>0)&(med>0)
        db=np.full(med.shape,np.nan)
        db[valid]=10*np.log10(med[valid])
        powers[band]=db
        row[band+'_input_sha256']=hashlib.sha256(subset.tobytes()).hexdigest()
        row[band+'_noise_already_removed']=applied
    valid=ocean()&np.isfinite(powers['hh'])&np.isfinite(powers['hv'])
    row['resolved_dual_cells']=int(valid.sum())
    masks={}
    for name,(h,v) in THRESHOLDS.items():
        labs,_=label(valid&(powers['hh']<=h)&(powers['hv']<=v),np.ones((3,3)))
        sizes=np.bincount(labs.ravel())
        chosen=(labs>0)&(sizes[labs]>=10)
        masks[name]=chosen
        row[name+'_dark_cells']=int(chosen.sum())
        row[name+'_nearest_dark_m']=R[chosen].min() if chosen.any() else np.nan
    np.savez_compressed(folder/'measurement.npz',hh=powers['hh'],hv=powers['hv'],valid=valid,**masks)
    print(scene,row['resolved_dual_cells'],flush=True)
    return row

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--eligible-gates',type=Path,
                        help='For extensions, sample only passes before confirmed chick-rearing submergences')
    a=parser.parse_args()
    a.cache.mkdir(exist_ok=True,parents=True)
    eligible=None
    period=PERIOD
    if a.eligible_gates:
        gates=pd.read_csv(a.eligible_gates)
        keep=gates.chick_supported & gates.status_2.eq('detected') & gates.gate_clock_utc_offset_h.eq(13)
        eligible=pd.to_datetime(gates.loc[keep,'gate_utc'],utc=True)
        earliest=eligible.min() - pd.Timedelta(hours=24)
        period=f'{earliest:%Y-%m-%dT00:00:00Z}/{eligible.max():%Y-%m-%dT23:59:59Z}'
    response=get(STAC,{'bbox':BOUNDS,'datetime':period,'collections':'sentinel-1-grd','limit':100}).json()
    assert not any(l['rel']=='next' for l in response['links'])
    items=[s for s in response['features'] if s['id'][4:11]=='EW_GRDM' and s['properties']['sar:polarizations']==['HH','HV']]
    if eligible is not None:
        def before(s):
            dt=(eligible-pd.Timestamp(s['properties']['end_datetime'])).dt.total_seconds()/3600
            return dt.between(0,24).any()
        items=[s for s in items if before(s)]
        print(len(items),'date-eligible dual-pol scenes',flush=True)
    if items:
        token()
        ocean()
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(lambda item:process(item,a.cache),items))
    if rows:
        table=pd.DataFrame(rows).sort_values('time_utc')
    else:
        table=pd.DataFrame(columns=['scene','time_utc','start_utc','end_utc','ocean_cells','resolved_dual_cells',
                                    'polarizations',*[f'{t}_nearest_dark_m' for t in THRESHOLDS]])
    table.to_csv(a.output,index=False,float_format='%.6f')
