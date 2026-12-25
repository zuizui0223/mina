"""Re-extract historical annual DJF fields from exact original stores. No future outcomes calculated.
Rebuild native geometry and mapping using the original implementation, verify archived climatologies.
Output annual variances for the unchanged marine centre IDs, no new mask.
"""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"ecological_connection"))
import cmip6_offshore_accessibility as c
native=c.native
def main(catalog,old,out,model):
    out.mkdir(exist_ok=True,parents=True)
    with np.load(old/"offshore_fields.npz",allow_pickle=False) as z:a={k:z[k] for k in ("sample_id","lat","lon","valid","mapping_km","native_index","past","early","late")}
    rec=json.loads((old/"receipt.json").read_text());assert rec["model"]==model and rec["status"]=="EXECUTED"
    meta=json.loads(catalog.read_text());stores={(r["variable_id"],r["experiment_id"]):r for r in meta["stores"] if r["source_id"]==model}
    assert len(stores)==9 and all(r["status"]=="verified_metadata" for r in stores.values())
    assert len(a["sample_id"])==34135
    oldstores={(r["variable"],r["experiment"]):r for r in rec["sources"]}
    assert set(oldstores)==set(stores)
    for key,s in stores.items():
        assert oldstores[key]["zstore"]==s["zstore"] and oldstores[key]["metadata_sha256"]==s["metadata_sha256"]
    gs={};maps={};base=("siconc","historical")
    for key in [base]+sorted(set(stores)-{base}):
        v,e=key
        with native.open_store(stores[key]) as ds:
            la,lo,_=native.geometry(ds,v);g=c.unique_centers(la,lo);c.timeindices(ds,e)
        gs[key]=g
        if key==base:ref=g;maps[key]=np.arange(len(g["y"]));continue
        m,stat=c.correspondence(ref,g);assert stat["match_fraction"]>=.95;maps[key]=m
    common=np.logical_and.reduce([x>=0 for x in maps.values()])
    for v in c.AXES:
        key=(v,"historical");g=gs[key];sel=np.flatnonzero(common);j=maps[key][sel]
        with native.open_store(stores[key]) as ds:
            ix=c.timeindices(ds,"historical")
            q=native.normalize(ds[v].isel(time=[ix[0],ix[1],ix[2]]).values,v,ds[v].attrs["units"])
        good=np.isfinite(q[:,g["y"][j],g["x"][j]]).all(0);common[sel[~good]]=False
    ids=np.flatnonzero(common);assert len(ids)>=100
    tree=cKDTree(ref["xyz"][ids]);_,j=tree.query(native.xyz(a["lat"],a["lon"]));mapped=ids[j]
    md=native.GEOD.inv(a["lon"],a["lat"],ref["lon"][mapped],ref["lat"][mapped])[2]/1000
    ok=np.isfinite(md)&(md<=100)
    selected=np.unique(mapped[ok]);back=np.searchsorted(selected,mapped);back[~ok]=0
    assert np.array_equal(back,a["native_index"])
    assert np.allclose(md,a["mapping_km"],atol=1e-7,rtol=0,equal_nan=True)
    good=a["valid"];assert np.all(ok[good])
    vout=[];dout=[];errors=[]
    t=np.arange(20,dtype=float)-9.5
    for axis,v in enumerate(c.AXES):
        key=(v,"historical");g=gs[key];j=maps[key][selected]
        with native.open_store(stores[key]) as ds:
            la,lo,_=native.geometry(ds,v);assert native.arrayhash(la)==g["lat_sha256"] and native.arrayhash(lo)==g["lon_sha256"]
            x=c.model_extract(ds,v,"historical",g["y"][j],g["x"][j]).reshape(20,3,len(selected))
        x=x[:,:,back];assert np.isfinite(x[:,:,good]).all()
        for k,sl in [("past",slice(None)),("early",slice(0,10)),("late",slice(10,None))]:
            er=float(np.max(np.abs(x[sl][:,:,good].mean(0)-a[k][:,good,axis])));assert er<1e-8,(v,k,er);errors.append(er)
        z=x[:,:,good];centered=z-z.mean(0);res=centered-np.einsum("y,mc->ymc",t,np.einsum("y,ymc->mc",t,centered)/(t@t))
        vv=np.full((3,len(good)),np.nan);dd=vv.copy()
        vv[:,good]=z.var(0,ddof=1);dd[:,good]=np.sum(res**2,axis=0)/18
        assert np.isfinite(vv[:,good]).all() and np.isfinite(dd[:,good]).all() and (vv[:,good]>=0).all()
        vout.append(vv);dout.append(dd);print("ANNUAL_AXIS",model,v,"replay",max(errors),flush=True)
    np.savez_compressed(out/"annual_variance.npz",sample_id=a["sample_id"],valid=good,variance=np.stack(vout,-1),detrended_variance=np.stack(dout,-1))
    receipt=dict(status="EXECUTED",model=model,institution=rec["institution"],years=20,months=[1,2,12],centers=len(good),valid=int(good.sum()),replay_max_error=max(errors),detrended_df=18,annual_df=19)
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
