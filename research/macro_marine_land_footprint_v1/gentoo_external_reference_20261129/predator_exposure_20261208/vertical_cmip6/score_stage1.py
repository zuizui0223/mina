"""Score matched-support vertical fields. No interpolation or new data selection."""
import sys,json,zipfile,io
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from pyproj import Geod
O=Path("vertical_pilot")
G=Geod(ellps="WGS84")
TILES=[146398,147097,147099,147788,147789,147799,147800,148488,148500,149898,150601,151299,151999,154101,154801,154802,154803,155501,155502,156202,156203,156895,156896,156902,156903,157601,158301,158302,159697,159702,160398,160402,160403,161103,161104,161804,161805,167409]
model=sys.argv[1];cal=pd.read_csv(sys.argv[2]).set_index("model");sc=cal.loc[model,["sst","sss"]].to_numpy(float)
SC=[("annual_sd",v,sc*v) for v in [.5,1.,2.]]+[("absolute",1.,np.array([.25,.1]))]
def load(z,n):
 with np.load(io.BytesIO(z.read(n)),allow_pickle=False) as a:return dict(a)
with np.load(O/"vertical_fields.npz",allow_pickle=False) as zz:a=dict(zz)
with zipfile.ZipFile("surface.zip") as zz:
 old=load(zz,"offshore_fields.npz");rec=json.loads(zz.read("receipt.json"))
with zipfile.ZipFile("frame.zip") as zz:f=pd.read_csv(zz.open("opportunity_tiles.csv")).query("band_km==5 and tile in @TILES").sort_values("tile")
assert len(f)==38 and f.block.nunique()==4
idx=a["raw_index"];z=a["depth_m"];exps=["historical","ssp245","ssp585"];keys={"historical":"past","ssp245":"ssp245_2081-2100","ssp585":"ssp585_2081-2100"}
assert np.array_equal(a["sample_id"],old["sample_id"][idx]) and np.array_equal(a["native_index"],old["native_index"][idx])
wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in exps])
# A deep target may exist only if its shallow level exists; this is a common, not scenario-dependent mask.
wet=wet&wet[:,0,None]
ni=a["native_index"];_,first,iv=np.unique(ni,return_index=True,return_inverse=True)
for e in exps:np.testing.assert_array_equal(a[e],a[e][:,first[iv],:,:])
assert np.array_equal(wet,wet[first[iv]])
compat=[]
for e in exps:
 v=a[e][:,wet[:,0],0,:];u=old[keys[e]][:,idx[wet[:,0]],1:];d=v-u
 compat.append(dict(experiment=e,n_centers=int(wet[:,0].sum()),mean_abs_T=float(abs(d[:,:,0]).mean()),mean_abs_S=float(abs(d[:,:,1]).mean()),max_abs_T=float(abs(d[:,:,0]).max()),max_abs_S=float(abs(d[:,:,1]).max())))
rows=[];fixed=[];support=[];checks=0
for tile in f.itertuples():
 d=G.inv(np.full(len(idx),tile.lon),np.full(len(idx),tile.lat),a["lon"],a["lat"])[2]/1000
 q0=np.flatnonzero((d>2)&(d<=100));c0=np.flatnonzero((d>2)&(d<=1000))
 assert len(q0)>=5 and len(c0)>=20
 for roster,mask in [("wet_depth",wet[:,0]),("complete_column",wet.all(1))]:
  q=q0[mask[q0]];c=c0[mask[c0]]
  gate=len(q)>=5 and len(c)>=20 and len(q)>=.8*len(q0) and len(c)>=.8*len(c0)
  support.append(dict(model=model,tile=tile.tile,block=tile.block,roster=roster,query_original=len(q0),target_original=len(c0),query_valid=len(q),target_valid=len(c),eligible=gate))
  if not gate:continue
  _,qi,qinv,qcount=np.unique(ni[q],return_index=True,return_inverse=True,return_counts=True);qr=q[qi];w=qcount/len(q)
  _,ci,cinv=np.unique(ni[c],return_index=True,return_inverse=True);cr=c[ci];rr=np.full(len(cr),np.inf);np.minimum.at(rr,cinv,d[c]);wc=wet[cr]
  for e in exps[1:]:
   acc={j:[] for j in range(4)};lev={j:[] for j in range(4)}
   for m in range(3):
    x=a["historical"][m,qr,0,:];y=a[e][m,cr,:,:]
    ds=np.abs(x[:,None,None,:]-y[None,:,:,:])
    for j,(method,mult,tol) in enumerate(SC):
     hit=(ds[:,:,:,0]/tol[0]<=1+1e-10)&(ds[:,:,:,1]/tol[1]<=1+1e-10)&wc[None,:,:]
     found=hit.any(1);sh=found[:,0];c50=found[:,z<=50].any(1);c100=found.any(1)
     assert np.all(~sh|c50) and np.all(~c50|c100)
     r50=~sh&c50;r100=~sh&c100
     mind=np.min(np.where(hit,rr[None,:,None],np.inf),axis=1)
     radius=mind.min(1);dep=np.min(np.where(found,z[None,:],np.inf),axis=1)
     wm=lambda x:float(w@x)
     oldq=old["past"][m,idx[q],1:];oldy=old[keys[e]][m,idx[c],1:];oldq0=old["past"][m,idx[q0],1:];oldy0=old[keys[e]][m,idx[c0],1:]
     ol=float((cKDTree(oldy/tol).query(oldq/tol,p=np.inf)[0]>1+1e-10).mean())
     ol0=float((cKDTree(oldy0/tol).query(oldq0/tol,p=np.inf)[0]>1+1e-10).mean())
     acc[j].append(dict(shallow_loss=wm(~sh),cap50_loss=wm(~c50),cap100_loss=wm(~c100),old_surface_common_loss=ol,old_surface_full_loss=ol0,recover50=wm(r50),recover100=wm(r100),recover100_local=wm(r100&(radius<=100)),recover100_far=wm(r100&(radius>100)),recover_depth_mass=wm(np.where(r100,dep,0)),recover_radial_mass=wm(np.where(r100,radius,0))))
     if roster=="wet_depth":
      same=(hit[:,:,0,None]&wc[None,:,:]).any(1)
      for l,depth in enumerate(z):
       if not wc[:,l].any():continue
       lev[j].append(dict(depth_m=depth,target_fraction=float(wet[c,l].mean()),surface_loss=wm(~same[:,l]),fixed_depth_loss=wm(~found[:,l]),depth_only_match=wm(~same[:,l]&found[:,l]),surface_only_match=wm(same[:,l]&~found[:,l])))
     if tile.tile in set(f.groupby("block").tile.min()) and roster=="wet_depth":
      for cap,expected in [(z[0],sh),(50,c50),(100,c100)]:
       raw=a[e][m,c,:,:][:,z<=cap,:];good=wet[c][:,z<=cap];raw=raw[good]
       check=cKDTree(raw/tol).query(a["historical"][m,q,0,:]/tol,p=np.inf)[0]<=1+1e-10
       np.testing.assert_array_equal(check,expected[qinv]);checks+=len(q)
   for j,(method,mult,tol) in enumerate(SC):
    v=pd.DataFrame(acc[j]).mean().to_dict();assert abs(v["recover100"]-v["shallow_loss"]+v["cap100_loss"])<1e-12
    assert abs(v["recover100"]-v["recover100_local"]-v["recover100_far"])<1e-12
    rows.append(dict(model=model,institution=rec["institution"],tile=tile.tile,block=tile.block,roster=roster,scenario=e,method=method,scale=mult,**v))
    if lev[j]:
     for depth,b in pd.DataFrame(lev[j]).groupby("depth_m"):
      fixed.append(dict(model=model,tile=tile.tile,block=tile.block,scenario=e,method=method,scale=mult,depth_m=depth,**b.drop(columns="depth_m").mean().to_dict()))
pd.DataFrame(support).to_csv(O/"tile_support.csv",index=False);pd.DataFrame(compat).to_csv(O/"surface_compatibility.csv",index=False)
D=pd.DataFrame(rows);D.to_csv(O/"tile_scores.csv",index=False);pd.DataFrame(fixed).to_csv(O/"fixed_depth.csv",index=False)
s=dict(status="EXECUTED" if len(D) else "SUPPORT_HOLD",model=model,rows=len(D),wet_tiles=sum(x["eligible"] and x["roster"]=="wet_depth" for x in support),complete_tiles=sum(x["eligible"] and x["roster"]=="complete_column" for x in support),checks=checks,depth_m=z.tolist(),valid_centers_by_depth=wet.sum(0).tolist(),surface_compatibility=compat)
(O/"score_qa.json").write_text(json.dumps(s,indent=2));print("SCORE_QA",json.dumps(s),flush=True)
if len(D):
 print(D.query("method=='annual_sd' and scale==1").groupby(["roster","scenario"])[["shallow_loss","cap50_loss","cap100_loss","old_surface_common_loss"]].mean().to_string(),flush=True)
