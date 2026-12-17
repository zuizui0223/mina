import sys
sys.path.insert(0, 'B')
from run import cfg, get_archive, dists, read_np
import base64, io, zipfile, zlib
import pandas as pd
import numpy as np

z = zipfile.ZipFile('climate.zip')
def table(name, member):
    with zipfile.ZipFile(io.BytesIO(z.read(name+'.zip'))) as a:
        return pd.read_csv(a.open(member+'.csv'))

geo = read_np(z.read('original_surface_geometry.zip'), None, 'offshore_fields.npz')
tiles = table('regional_frame','opportunity_tiles').query('band_km==5 and recorded_modern==1')
frame = tiles.merge(table('original_surface_geometry','tile_support').query('eligible==True')[['tile']],
                    on='tile',validate='1:1')
assert len(frame)==108
mask = np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(cfg['MASK'])),np.uint8))[:34135].astype(bool)
b = pd.concat([pd.read_csv('bio/'+s+'_tracks.csv') for s in 'acg'],ignore_index=True)
assert len(b)==300 and not b.duplicated(['dep','seconds']).any()
b = b.query('seconds==300 and rmax<=80 and q95<=80')
r = b.rmax.to_numpy()
fields = []
for model in cfg['MODELS']:
    a = next(get_archive(z,model))[0]
    j = np.argmin(abs(a['depth_m']-30))
    wet = np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in ['historical','ssp245','ssp585']])
    idx = a['raw_index']
    assert mask[idx].all() and len(np.unique(idx))==len(idx)
    fields.append((idx, wet[:,0] & wet[:,j]))
assert len(fields)==13
sites, rows = [], []
for site in frame.itertuples():
    D = dists(site.lat,site.lon,geo['lat'],geo['lon'])
    raw = np.sort(D[(D>2)&(D<=100)&mask])
    n = np.searchsorted(raw,r,side='right')
    eligible = np.ones(len(b),bool)
    for idx, wet in fields:
        d = D[idx]
        cand = (d>2)&(d<=100)
        q = np.sort(d[cand & wet])
        if cand.sum()!=len(raw) or len(q)<max(5,.8*len(raw)):
            break
        cover = np.searchsorted(q,r,side='right')
        eligible &= (cover>=5)&(cover>=.8*n)
    else:
        sites.append(site.tile)
        rows.extend((site.tile,'room',t.species,t.dep) for t in b[eligible].itertuples())
assert len(sites)==90
frame.loc[frame.tile.isin(sites),['tile','lat','lon','block']].to_csv('roster.csv',index=False)
sub = pd.DataFrame(rows,columns=['tile','subset','species','dep'])
assert sub.dep.nunique()==50
sub.to_csv('joint/extra_support.csv',index=False)
print(len(sites),len(rows),sub.dep.nunique())
