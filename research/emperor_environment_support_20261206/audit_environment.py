#!/usr/bin/env python3
"""Pinned, outcome-blind emperor marine support audit. See PROTOCOL.md.

Downloads only colony attributes, GLORYS coordinate/chunk data and OSI SIC.
Does not import any biological response file. Native Zarr v2 chunks are decoded
using their published compressor, dtype, fill, scale and offset metadata.
"""
from __future__ import annotations
import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import hashlib
import io
import json
import math
from pathlib import Path
import threading
import time
import urllib.request

import h5py
import numpy as np
import pandas as pd
from numcodecs import get_codec
from pyproj import Geod
from scipy.spatial import cKDTree

AUTHOR_COMMIT = '13f71112da43c1fd082273677757b41c550457ed'
COLONIES = f'https://raw.githubusercontent.com/davidiles/EMPE_Global/{AUTHOR_COMMIT}/data/colony_attributes.csv'
STORE = ('https://s3.waw3-1.cloudferro.com/mdl-arco-time-025/arco/'
         'GLOBAL_MULTIYEAR_PHY_001_030/cmems_mod_glo_phy_my_0.083deg_P1M-m_202311/timeChunked.zarr')
OSI = ('https://thredds.met.no/thredds/fileServer/osisaf/met.no/reprocessed/ice/'
       'conc_450a1_files/monthly/{year}/ice_conc_sh_ease2-250_cdr-v3p1_{year}{month:02d}.nc')
MONTHS = [(y, m) for y in range(2008, 2019) for m in range(1, 13)]
RADII = (50, 100, 200)
G = Geod(ellps='WGS84')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def xyz(lat, lon):
    a, b = np.deg2rad(lat), np.deg2rad(lon)
    return np.column_stack([np.cos(a)*np.cos(b), np.cos(a)*np.sin(b), np.sin(a)])

def chord(km):
    # 6330 km is below WGS84's minimum local curvature radius globally.
    return 2*np.sin(np.asarray(km)/6330/2)

def distances(a, b, lat, lon):
    return G.inv(np.full(len(lat), b), np.full(len(lat), a), lon, lat)[2]/1000

class Fetch:
    def __init__(self, cache):
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.receipts = {}
        self.lock = threading.Lock()

    def get(self, url, cap=8_000_000):
        p = self.cache/(sha(url.encode())+'.bin')
        if p.exists():
            data = p.read_bytes()
        else:
            for attempt in range(3):
                try:
                    req = urllib.request.Request(url, headers={'User-Agent':'academic-feasibility-audit/1.0'})
                    with urllib.request.urlopen(req, timeout=40) as f:
                        data = f.read(cap+1)
                    if len(data) > cap:
                        raise ValueError(f'byte cap exceeded: {url}')
                    p.write_bytes(data)
                    break
                except Exception:
                    if attempt == 2:
                        raise
                    time.sleep(1+attempt)
        if len(data) > cap:
            raise ValueError('cached source exceeds cap')
        with self.lock:
            self.receipts[url] = {'url':url, 'bytes':len(data), 'sha256':sha(data), 'cache_name':p.name}
        return data

class NativeGlorys:
    def __init__(self, fetch):
        self.fetch = fetch
        self.meta_bytes = fetch.get(STORE+'/.zmetadata')
        self.meta = json.loads(self.meta_bytes)['metadata']
        self.lat = self.vector('latitude')
        self.lon = self.vector('longitude')
        self.elev = self.vector('elevation')
        self.time = pd.Timestamp('1950-01-01')+pd.to_timedelta(self.vector('time'), unit='h')
        self.depth = int(np.argmin(abs(self.elev)))
        assert abs(float(self.elev[self.depth])+0.49402499198913574) < 1e-5
        assert np.all(np.diff(self.lat)>0) and np.all(np.diff(self.lon)>0)
        self.nlat = int(np.flatnonzero(self.lat<=-50)[-1])+1
        self.time_index = {(x.year,x.month):i for i,x in enumerate(self.time)}
        assert all(x in self.time_index for x in MONTHS)

    def decode(self, name, chunk):
        m = self.meta[name+'/.zarray']
        assert not m.get('filters') and m['order']=='C' and m['zarr_format']==2
        raw = self.fetch.get(STORE+'/'+name+'/'+'.'.join(map(str,chunk)))
        b = get_codec(m['compressor']).decode(raw)
        a = np.frombuffer(b, dtype=m['dtype']).reshape(m['chunks'])
        return a

    def vector(self, name):
        m = self.meta[name+'/.zarray']
        assert len(m['shape'])==1
        return np.concatenate([self.decode(name,(j,)) for j in range(math.ceil(m['shape'][0]/m['chunks'][0]))])[:m['shape'][0]]

    def surface(self, name, ym):
        m = self.meta[name+'/.zarray']
        assert m['chunks'][:2]==[1,1] and self.nlat<=m['chunks'][2]
        a = np.concatenate([self.decode(name,(self.time_index[ym],self.depth,0,j))[0,0,:self.nlat,:]
                            for j in range(math.ceil(len(self.lon)/m['chunks'][3]))], axis=1)[:,:len(self.lon)]
        attrs = self.meta[name+'/.zattrs']
        v = a.astype('float64')*attrs.get('scale_factor',1)+attrs.get('add_offset',0)
        v[a==m['fill_value']] = np.nan
        return v

def scalar_attr(v):
    return np.asarray(v).ravel()[0].item()

def read_osi(raw, ym):
    with h5py.File(io.BytesIO(raw),'r') as f:
        version = f.attrs['product_version']
        if isinstance(version,bytes): version=version.decode()
        assert version=='3.1', version
        date = dt.datetime(1978,1,1)+dt.timedelta(seconds=float(f['time'][0]))
        assert (date.year,date.month)==ym
        lat,lon = f['lat'][:].ravel(),f['lon'][:].ravel()
        a,q = f['ice_conc'][0].ravel(),f['status_flag'][0].ravel()
        sic = a.astype(float)*scalar_attr(f['ice_conc'].attrs['scale_factor'])
        qvalid = q!=scalar_attr(f['status_flag'].attrs['_FillValue'])
        marine = qvalid & ((q&3)==0) & np.isfinite(lat) & np.isfinite(lon)
        valid = marine & (a!=scalar_attr(f['ice_conc'].attrs['_FillValue'])) & np.isfinite(sic) & (sic>=0) & (sic<=100)
        flag_defs = {k:np.asarray(v).tolist() for k,v in f['status_flag'].attrs.items() if k in ('flag_masks','flag_meanings')}
        for k,v in flag_defs.items():
            if isinstance(v,bytes): flag_defs[k]=v.decode()
        return lat,lon,marine,valid,q,flag_defs

def exact_nearest(tree, lat, lon, targets_lat, targets_lon):
    """Exact geodesic minimum after conservative candidate enumeration."""
    _,near = tree.query(xyz(targets_lat,targets_lon),k=1)
    chosen,minimum = [],[]
    for a,b,j in zip(targets_lat,targets_lon,near):
        upper = float(G.inv(b,a,float(lon[j]),float(lat[j]))[2])/1000
        candidates = np.asarray(tree.query_ball_point(xyz([a],[b])[0],chord(max(30.,upper+1e-4))),dtype=int)
        assert len(candidates)
        d = distances(a,b,lat[candidates],lon[candidates])
        best = int(np.argmin(d))
        chosen.append(candidates[best]);minimum.append(d[best])
    return np.asarray(chosen),np.asarray(minimum)

def write_csv(path, rows):
    assert rows
    with Path(path).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def run(cache, out, workers):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    fetch=Fetch(cache)
    cb=fetch.get(COLONIES)
    (out/'sources').mkdir(exist_ok=True)
    (out/'sources'/'colony_attributes.csv').write_bytes(cb)
    colonies=pd.read_csv(io.BytesIO(cb))
    assert len(colonies)==50 and colonies.site_id.nunique()==50 and colonies.ice_reg.nunique()==8
    assert np.isfinite(colonies[['lat','lon']]).all().all()
    records=colonies.to_dict('records')
    nc=NativeGlorys(fetch)
    (out/'sources'/'glorys_metadata.json').write_bytes(nc.meta_bytes)
    mask=nc.surface('so',(2011,9))
    gy,gx=np.nonzero(np.isfinite(mask)&(mask>=20)&(mask<=42))
    assert len(gy)==1_101_879, len(gy)
    glat,glon=nc.lat[gy],nc.lon[gx]
    tree=cKDTree(xyz(glat,glon))
    print('SOURCE_GRID_READY',json.dumps({'colonies':50,'wet_cells':len(gy),'depth_m':float(nc.elev[nc.depth])}),flush=True)
    base=read_osi(fetch.get(OSI.format(year=2011,month=9)),(2011,9))
    olat,olon,omarine,_,_,flags=base
    fingerprint=sha(np.ascontiguousarray(np.column_stack([olat,olon])).tobytes())
    allids=np.flatnonzero(omarine&(olat<-50))
    od={r['site_id']:distances(r['lat'],r['lon'],olat[allids],olon[allids]) for r in records}
    selected=np.logical_or.reduce([(v>2)&(v<=200) for v in od.values()])
    ids=allids[selected]
    od={k:v[selected] for k,v in od.items()}
    nearest,mapping_distance=exact_nearest(tree,glat,glon,olat[ids],olon[ids])
    mapped=mapping_distance<=25
    cell_y,cell_x=gy[nearest],gx[nearest]
    cnear,cnd=exact_nearest(tree,glat,glon,colonies.lat.to_numpy(),colonies.lon.to_numpy())
    # Native cell counts reflect the native mask, independent of OSI sampling.
    native=[]
    for r,j,dnear in zip(records,cnear,cnd):
        cand=np.asarray(tree.query_ball_point(xyz([r['lat']],[r['lon']])[0],chord(200.001)),int)
        ds=distances(r['lat'],r['lon'],glat[cand],glon[cand])
        for radius in RADII:
            native.append({'site_id':r['site_id'],'site_name':r['site_name'],'ice_reg':r['ice_reg'],'radius_km':radius,
                           'native_wet_centres':int(((ds>2)&(ds<=radius)).sum()),'nearest_native_wet_km':float(dnear)})
    mapping=[]
    for k,j in enumerate(ids):
        mapping.append({'osi_flat_id':int(j),'osi_lat':float(olat[j]),'osi_lon':float(olon[j]),
                        'glorys_y':int(cell_y[k]),'glorys_x':int(cell_x[k]),
                        'glorys_lat':float(nc.lat[cell_y[k]]),'glorys_lon':float(nc.lon[cell_x[k]]),
                        'mapping_km':float(mapping_distance[k]),'mapped_within25km':bool(mapped[k])})
    write_csv(out/'mapping.csv',mapping)
    write_csv(out/'native_grid_support.csv',native)
    print('MAPPING_READY',json.dumps({'reference_marine_centres':len(ids),'mapped_within25km':int(mapped.sum())}),flush=True)
    # Download original OSI files concurrently, decode HDF5 serially.
    def getice(ym):
        return fetch.get(OSI.format(year=ym[0],month=ym[1]))
    icevalid=[];iceflags=[]
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for ym,raw in zip(MONTHS,ex.map(getice,MONTHS)):
            la,lo,ma,va,q,_=read_osi(raw,ym)
            assert sha(np.ascontiguousarray(np.column_stack([la,lo])).tobytes())==fingerprint
            icevalid.append(va[ids]);iceflags.append(q[ids])
    icevalid=np.asarray(icevalid);iceflags=np.asarray(iceflags)
    print('OSI_CALENDAR_COMPLETE',len(MONTHS),flush=True)
    # Thread only the retrieval/decompression of independent GLORYS fields.
    def hydro(ym):
        sal=nc.surface('so',ym)[cell_y,cell_x]
        temp=nc.surface('thetao',ym)[cell_y,cell_x]
        valid=np.isfinite(sal)&(sal>=20)&(sal<=42)&np.isfinite(temp)&(temp>=-4)&(temp<=25)
        return valid
    hvalid=[]
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for j,valid in enumerate(ex.map(hydro,MONTHS)):
            hvalid.append(valid)
            if (j+1)%12==0:
                print('HYDRO_CALENDAR_COMPLETE',MONTHS[j][0],j+1,flush=True)
    hvalid=np.asarray(hvalid)
    joint=icevalid&hvalid&mapped[None,:]
    # Persist boolean support only, not environmental predictor magnitudes.
    np.savez_compressed(out/'support_masks.npz',osi_id=ids,year=np.array([x[0] for x in MONTHS]),
                        month=np.array([x[1] for x in MONTHS]),ice_valid=icevalid,
                        hydro_valid=hvalid,mapping_valid=mapped,joint_valid=joint,status_flag=iceflags)
    monthly=[];summary=[]
    native_lookup={(x['site_id'],x['radius_km']):x for x in native}
    for r in records:
        for radius in RADII:
            idx=(od[r['site_id']]>2)&(od[r['site_id']]<=radius)
            den=int(idx.sum());data=joint[:,idx]
            ratios=data.sum(1)/den if den else np.zeros(len(MONTHS))
            for j,(y,m) in enumerate(MONTHS):
                monthly.append({'site_id':r['site_id'],'ice_reg':r['ice_reg'],'radius_km':radius,'year':y,'month':m,
                                'fixed_osi_marine_centres':den,'joint_valid_centres':int(data[j].sum()),
                                'joint_fraction':float(ratios[j]),'ice_invalid_centres':int((~icevalid[j,idx]).sum()),
                                'hydro_invalid_centres':int((~hvalid[j,idx]).sum()),'unmapped_centres':int((~mapped[idx]).sum())})
            for first_year in (2008,2009):
                use=np.array([y>=first_year for y,m in MONTHS])
                common=idx&joint[use].all(0)
                n=int(common.sum());distinct=len(set(zip(cell_y[common],cell_x[common])))
                frac=n/den if den else 0.
                yr_pass=[]
                for y in range(first_year,2019):
                    ix=np.array([yy==y for yy,mm in MONTHS])
                    yr_pass.append(bool(np.all(ratios[ix]>=.8)))
                summary.append({'site_id':r['site_id'],'site_name':r['site_name'],'ice_reg':r['ice_reg'],
                                'lat':r['lat'],'lon':r['lon'],'radius_km':radius,'first_year':first_year,'last_year':2018,
                                'months_audited':int(use.sum()),'fixed_osi_marine_centres':den,'common_joint_centres':n,
                                'distinct_common_glorys_cells':distinct,'common_fraction':frac,
                                'minimum_monthly_fraction':float(ratios[use].min()),
                                'months_ge80pct':int((ratios[use]>=.8).sum()),'years_all12_ge80pct':int(sum(yr_pass)),
                                'spatial_mapping_exclusions':int((idx&~mapped).sum()),
                                'any_ice_missing_centres':int((idx&~icevalid[use].all(0)).sum()),
                                'any_hydro_missing_centres':int((idx&mapped&~hvalid[use].all(0)).sum()),
                                'native_wet_centres':native_lookup[r['site_id'],radius]['native_wet_centres'],
                                'nearest_native_wet_km':native_lookup[r['site_id'],radius]['nearest_native_wet_km'],
                                'passes_physical_screen':bool(frac>=.8 and n>=5 and distinct>=5)})
    write_csv(out/'monthly_coverage.csv',monthly)
    write_csv(out/'colony_coverage.csv',summary)
    region=[]
    for first_year in (2008,2009):
        for radius in RADII:
            for reg in sorted(colonies.ice_reg.unique()):
                rs=[x for x in summary if x['first_year']==first_year and x['radius_km']==radius and x['ice_reg']==reg]
                region.append({'ice_reg':reg,'radius_km':radius,'first_year':first_year,'colonies':len(rs),
                               'colonies_passing':sum(x['passes_physical_screen'] for x in rs),
                               'minimum_coverage':min(x['common_fraction'] for x in rs),
                               'maximum_coverage':max(x['common_fraction'] for x in rs)})
    write_csv(out/'region_coverage.csv',region)
    totals=[]
    for first_year in (2008,2009):
        for radius in RADII:
            rs=[x for x in summary if x['first_year']==first_year and x['radius_km']==radius]
            good=[x for x in rs if x['passes_physical_screen']]
            totals.append({'first_year':first_year,'radius_km':radius,'colonies':50,'passing_colonies':len(good),
                           'regions_with_passing_colonies':len({x['ice_reg'] for x in good}),
                           'failing_ids':[x['site_id'] for x in rs if not x['passes_physical_screen']],
                           'ge80pct_colonies':sum(x['common_fraction']>=.8 for x in rs)})
    result={'status':'EXECUTED_PHYSICAL_SUPPORT_AUDIT','biological_response_magnitudes_opened':False,'ecological_models_fitted':False,
            'colonies':50,'region_labels':8,'period':'2008-01 through 2018-12; biological-era subset 2009-01 through 2018-12',
            'source_author_commit':AUTHOR_COMMIT,'glorys_wet_cells_south50':len(gy),'surface_elevation_m':float(nc.elev[nc.depth]),
            'osi_grid_sha256':fingerprint,'osi_flag_definitions':flags,'unique_reference_osi_centres':len(ids),
            'unique_fixed_mapped_glorys_cells':len(set(zip(cell_y[mapped],cell_x[mapped]))),'totals':totals,
            'source_files_or_chunks':len(fetch.receipts),'source_bytes':sum(x['bytes'] for x in fetch.receipts.values()),
            'limits':['Native reanalysis coverage is not local in situ observation support.',
                      'OSI marine-centre coverage is not measured accessible-foraging area.',
                      'Eight geographic covariance regions do not establish statistical independence.',
                      'Annual fast ice, observation years, uncertainty propagation and environment separability are separate conditions.']}
    (out/'physical_summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    (out/'source_receipts.json').write_text(json.dumps(sorted(fetch.receipts.values(),key=lambda r:r['url']),indent=2)+'\n')
    print('FINAL_PHYSICAL_SUPPORT',json.dumps(result),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cache',required=True);p.add_argument('--out',required=True)
    p.add_argument('--workers',type=int,default=6);a=p.parse_args()
    run(a.cache,a.out,a.workers)
