"""Stage 2 extension of the frozen depth-defined reference estimand.
Same per-tile raw centre weights and support gates; exact L-infinity trees.
No changes to extraction or original surface calibration.
"""
import sys,json,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from pyproj import Geod

O=Path("vertical_pilot")
model=sys.argv[1]
cal=pd.read_csv(sys.argv[2]).set_index("model")
sc=cal.loc[model,["sst","sss"]].to_numpy(float)
assert np.isfinite(sc).all() and (sc>0).all()
TILES=[146398,147097,147099,147788,147789,147799,147800,148488,148500,149898,150601,151299,151999,154101,154801,154802,154803,155501,155502,156202,156203,156895,156896,156902,156903,157601,158301,158302,159697,159702,160398,160402,160403,161103,161104,161804,161805,167409]
with np.load(O/"vertical_fields.npz",allow_pickle=False) as zf:a=dict(zf)
with zipfile.ZipFile("frame.zip") as zz:
    f=pd.read_csv(zz.open("opportunity_tiles.csv")).query("band_km==5 and tile in @TILES").sort_values("tile")
with zipfile.ZipFile("surface.zip") as zz:
    rec=json.loads(zz.read("receipt.json"))
assert rec["model"]==model and len(f)==38 and f.block.nunique()==4
z=a["depth_m"]; exps=["historical","ssp245","ssp585"]
wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in exps])
wet=wet&wet[:,0,None]
ni=a["native_index"]
_,first,iv=np.unique(ni,return_index=True,return_inverse=True)
for e in exps: np.testing.assert_array_equal(a[e],a[e][:,first[iv]])
np.testing.assert_array_equal(wet,wet[first[iv]])
A={e:a[e][:,first,:] for e in exps}; W=wet[first]
levels=np.flatnonzero(z<=50)
sel=int(np.argmin(abs(z-30))); assert abs(z[sel]-30)<=10
G=Geod(ellps="WGS84")
reps=set(f.groupby("block").tile.min())
cols=["shallow_same","depth_same","depth_cap50","depth_cap100","shallow_cap50","shallow_cap100","depth_recover50","depth_recover100"]
rows=[];support=[];checks=0
def nearest(x,y,tol):
    assert len(y)>0 and np.isfinite(x).all() and np.isfinite(y).all()
    return cKDTree(y/tol).query(x/tol,p=np.inf)[0]
for t in f.itertuples():
    d=G.inv(np.full(len(ni),t.lon),np.full(len(ni),t.lat),a["lon"],a["lat"])[2]/1000
    q0=np.flatnonzero((d>2)&(d<=100));c0=np.flatnonzero((d>2)&(d<=1000))
    for j in levels:
        mask=wet[:,j]
        q=q0[mask[q0]];c=c0[mask[c0]]
        gate=len(q)>=5 and len(c)>=20 and len(q)>=.8*len(q0) and len(c)>=.8*len(c0)
        support.append(dict(model=model,tile=t.tile,block=t.block,depth=z[j],primary=j==sel,q=len(q),q0=len(q0),c=len(c),c0=len(c0),eligible=gate))
        if not gate:continue
        qs,counts=np.unique(iv[q],return_counts=True);cs=np.unique(iv[c]);w=counts/len(q)
        assert np.isclose(w.sum(),1)
        for e in exps[1:]:
            for method,tol,mults in [("annual_sd",sc,[.5,1,2]),("absolute",np.array([.25,.1]),[1])]:
                acc={m:[] for m in mults}
                for month in range(3):
                    x=A["historical"][month,qs,0];xd=A["historical"][month,qs,j]
                    y=A[e][month,cs]; ys=y[:,0];yd=y[:,j];y50=y[W[cs]&(z<=50)[None,:]];y100=y[W[cs]]
                    pairs=[(x,ys),(xd,yd),(xd,y50),(xd,y100),(x,y50),(x,y100)]
                    ds=[nearest(xx,yy,tol) for xx,yy in pairs]
                    for m in mults:
                        sh,deep,d50,d100,s50,s100=[v<=m*(1+1e-10) for v in ds]
                        assert np.all(~deep|d50) and np.all(~d50|d100) and np.all(~sh|s50) and np.all(~s50|s100)
                        acc[m].append([float(w@~v) for v in (sh,deep,d50,d100,s50,s100)]+[float(w@(~deep&d50)),float(w@(~deep&d100))])
                        if t.tile in reps and j==sel and month==0:
                            for (xx,yy),h in zip(pairs,[sh,deep,d50,d100,s50,s100]):
                                # Independent explicit test in small query batches to cap memory.
                                for start in range(0,len(xx),16):
                                    b=xx[start:start+16]
                                    delta=np.abs(b[:,None,:]-yy[None,:,:])/(tol*m)
                                    direct=(delta<=1+1e-10).all(axis=2).any(axis=1)
                                    np.testing.assert_array_equal(direct,h[start:start+16]);checks+=len(b)
                for m,values in acc.items():
                    v=np.mean(values,axis=0)
                    assert abs(v[1]-v[2]-v[6])<1e-12 and abs(v[1]-v[3]-v[7])<1e-12
                    rows.append(dict(model=model,institution=rec["institution"],tile=t.tile,block=t.block,depth=z[j],primary=j==sel,scenario=e,method=method,scale=m,**dict(zip(cols,v))))
D=pd.DataFrame(rows);S=pd.DataFrame(support)
D.to_csv(O/"depth_reference_tile.csv",index=False);S.to_csv(O/"depth_reference_support.csv",index=False)
assert len(D)>0
D.groupby(["model","institution","depth","primary","scenario","method","scale"],as_index=False).agg(**{c:(c,"mean") for c in cols},tiles=("tile","nunique")).to_csv(O/"depth_reference_model.csv",index=False)
old=pd.read_csv(O/"tile_scores.csv").query("roster=='wet_depth'")
cmp=D[D.depth==z[0]].merge(old,on=["tile","scenario","method","scale"],validate="one_to_one")
assert len(cmp)==len(old)==len(D[D.depth==z[0]])
err=float(np.max(abs(cmp[["shallow_same","shallow_cap50","shallow_cap100"]].to_numpy()-cmp[["shallow_loss","cap50_loss","cap100_loss"]].to_numpy())))
assert err<1e-10
qa=dict(model=model,status="EXECUTED" if S.query("primary and eligible").shape[0]>0 else "SUPPORT_HOLD",selected_depth=float(z[sel]),primary_tiles=int(S.query("primary and eligible").shape[0]),level_count=len(levels),rows=len(D),support_rows=len(S),shallow_replay_rows=len(cmp),max_shallow_replay_error=err,explicit_boolean_checks=checks)
(O/"depth_reference_qa.json").write_text(json.dumps(qa,indent=2));print(json.dumps(qa),flush=True)
