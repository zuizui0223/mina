"""Read-only audit of existing derived archives; no ecological model refit."""
import argparse, hashlib, zipfile, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from pyproj import Proj, Transformer
PINS={
15249745700:"5f883169cc78726d80f17a9427738a28da87a139233e049fe9201b83795e765f",
15249532378:"2c0fea532599e03b8a0f61b3833431d39fa48069b00dc716b246719c1a612049",
15249889624:"bac958ee1c96168e730a1f5c23c13614da6d3da322d04ee29ee504d857466e94",
15312730576:"58616f46bab484829604fdc4033451307542a0c8e90416de0881efdc68bae801",
15318290508:"e91a2b049bce5326f8c3b6efb8f42339b61cac24006d337a604ce4d1009af551",
15312268840:"d9b4f50461b36e2ab2f063f7c40bb5cf8ccfed2480e567416b6a8dad21ebb576",
15331151547:"96c9a2c466853ba9f9e36da49ce782eecc0f300e414f06815090b68b87a1fd00"}
def audit(root):
    zz={}
    for i,h in PINS.items():
        p=root/f"github-actions-artifact-{i}.zip"
        assert hashlib.sha256(p.read_bytes()).hexdigest()==h,i
        z=zipfile.ZipFile(p);assert z.testzip() is None;zz[i]=z
    def csv(i,n):return pd.read_csv(zz[i].open(n))
    p=csv(15249745700,"shared_aug_oct_tiles.csv")
    assert len(p)==1525 and p.block.nunique()==57
    X=p[["sic","sss","sst","p100"]].to_numpy(float)
    w=p.rock_pixels.to_numpy(float);w/=w.sum()
    C=X-w@X;C/=np.sqrt(w@C**2)
    R={}
    for mode in ["global","within_block"]:
        V=C.copy()
        if mode=="within_block":
            for ix in p.groupby("block").indices.values():
                V[ix]-=np.average(V[ix],weights=w[ix],axis=0)
        x=V[:,:3];y=V[:,3]
        beta=np.linalg.lstsq(x*np.sqrt(w[:,None]),y*np.sqrt(w),rcond=None)[0]
        R[mode]=float(1-(w@(y-x@beta)**2)/(w@y**2))
    m=csv(15249532378,"matching_weights.csv").query("mode=='shared_aug_oct' and design=='primary'")
    P=p.set_index("tile");matches={}
    for s,g in m.groupby("species"):
        ds=[]
        for r in g.itertuples():
            ids=list(map(int,r.matched_tile_ids.split(";")));v=list(map(float,r.weights.split(";")))
            assert len(ids)==len(v)==r.n_candidates and abs(sum(v)-1)<1e-10
            assert r.focal_tile not in ids and (P.loc[ids,"block"]==r.block).all()
            ds.append(P.loc[r.focal_tile,"p100"]-np.average(P.loc[ids,"p100"],weights=v))
        d=np.asarray(ds);b=g.block.to_numpy();lo=[d[b!=k].mean() for k in set(b)]
        matches[s]={"tiles":len(g),"blocks":len(set(b)),"difference":float(d.mean()),"lobo":[float(min(lo)),float(max(lo))]}
    f=csv(15249889624,"primary_tile_scenarios.csv")
    a=csv(15318290508,"tiles.csv")
    groups=list(f.groupby(["model","experiment","period"]))
    base=groups[0][1].sort_values("tile")
    obs=["siconc_observed","sos_observed","tos_observed"];fut=["siconc_conditional","sos_conditional","tos_conditional"]
    assert len(base)==1401 and base.block.nunique()==56 and len(groups)==12
    x=base[obs].to_numpy();mu=x.mean(0);sd=x.std(0);Z=(x-mu)/sd
    block=base.block.to_numpy();mask=block[:,None]==block[None,:]
    def nearest(y):
        d=cdist((y-mu)/sd,Z);d[mask]=np.inf;return d.min(1)
    h=nearest(x);th=float(np.quantile(h,.95));hist=h>th+1e-12
    flags={};conditional={};checks=0;err=0.
    for k,g in groups:
        g=g.sort_values("tile")
        assert np.array_equal(g.tile,base.tile) and np.array_equal(g.block,base.block)
        assert np.allclose(g[obs],x,atol=1e-10,rtol=0)
        v=a[(a.model==k[0])&(a.experiment==k[1])&(a.period==k[2])].sort_values("tile")
        y=g[fut].to_numpy();d=nearest(y);flag=d>th+1e-12
        assert np.array_equal(v.tile,g.tile) and np.array_equal(v.novel,flag)
        assert np.allclose(v.future_distance,d,atol=1e-10,rtol=0)
        err=max(err,float(np.max(abs(v.future_distance-d))));checks+=len(v);flags[k]=flag
        within=((y>=x.min(0))&(y<=x.max(0))).all(1)
        conditional["|".join(k)]={"within_n":int(within.sum()),"joint_only_n":int((flag&within).sum()),"novel_n":int(flag.sum())}
    A=base.rock_area_m2.to_numpy()
    tx=-3500000+(base.tile.to_numpy()%700+.5)*10000
    ty=3500000-(base.tile.to_numpy()//700+.5)*10000
    lon,lat=Transformer.from_crs(3031,4326,always_xy=True).transform(tx,ty)
    scale=Proj("EPSG:3031").get_factors(lon,lat).areal_scale
    # Approximate per-tile correction, not exact ellipsoidal polygon integration.
    Aapprox=A/scale
    consensus={}
    for e,t in sorted({k[1:] for k in flags}):
        M=np.stack([v for k,v in flags.items() if k[1:]==(e,t)])
        all3=M.all(0);any3=M.any(0)
        v=a[(a.model=="ACCESS-CM2")&(a.experiment==e)&(a.period==t)].sort_values("tile")
        u=v.unclipped.to_numpy(bool)
        q={"all_novel_tiles":int(all3.sum()),"all_novel_km2":float(A[all3].sum()/1e6),"all_novel_pct":float(100*A[all3].sum()/A.sum()),"disagree_tiles":int((any3&~all3).sum()),"all_non_novel_tiles":int((~any3).sum()),"new_novel_km2":float(A[all3&~hist].sum()/1e6),"unclipped_tiles":int(u.sum()),"unclipped_pct":float(100*A[all3&u].sum()/A[u].sum()),"approx_corrected_pct":float(100*Aapprox[all3].sum()/Aapprox.sum()),"approx_corrected_unclipped_pct":float(100*Aapprox[all3&u].sum()/Aapprox[u].sum()),"species":{}}
        for s in ["ADPE","CHPE","GEPE"]:
            keep=v["recorded_"+s].to_numpy(bool)
            q["species"][s]={"n":int(keep.sum()),"all_novel_n":int((keep&all3).sum()),"area_pct":float(100*A[keep&all3].sum()/A[keep].sum())}
        consensus["|".join([e,t])]=q
    return {"status":"INDEPENDENT_DERIVED_DATA_REPLAY","source_hashes":PINS,"R2":R,"matches":matches,"historical_threshold":th,"historical_flags":int(hist.sum()),"future_distance_checks":checks,"max_distance_error":err,"conditional":conditional,"consensus":consensus,"projected_area_km2":float(A.sum()/1e6),"tile_center_area_scale_range":[float(scale.min()),float(scale.max())],"approx_corrected_area_km2":float(Aapprox.sum()/1e6),"limits":"Tile-centre scale sensitivity only; exact equal-area polygon clipping not repeated. Existing derived fields, not independent original-source or ecological replication."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("inputs",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    a.output.write_text(json.dumps(audit(a.inputs),indent=2,allow_nan=False)+"\n")
