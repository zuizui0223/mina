"""Directional physical climate-analogue obstruction, not biological response.
Frozen before new outcomes. Use exactly 1346/108 coastal tiles, 27 models,
33,711 common marine centers, DJF, both periods/scenarios, local radius 100 km,
and 0.5/1/2 original thresholds. Compare local availability to the full-paired
artifact at every tile/model/period/scale/scenario.
For each historical query, ask whether dropping ONE signed tolerance bound
(SIC lower/upper, SST lower/upper, SSS lower/upper) restores a local analogue.
Nonexclusive rescues; partition missing queries into unique single-bound,
multiple alternative single-bound rescues, and no single-bound rescue.
This is a constraint diagnostic, not causal variable attribution or a new
biological tolerance. All six bounds retained. Same-center signed changes
summarized separately; no prediction of animal behavior, fitness or habitat.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT
AX=("sic_lower","sic_upper","sst_lower","sst_upper","sss_lower","sss_upper")
SC=("ssp245","ssp585")
PER=("2041-2060","2081-2100")
def classify(d,f):
    # query x candidate x 3; each candidate has a six-bit set of violated bounds.
    masks=np.zeros(d.shape[:2],np.uint8)
    for a in range(3):
        masks|=((d[:,:,a]<-f-1e-10).astype(np.uint8) << (2*a))
        masks|=((d[:,:,a]>f+1e-10).astype(np.uint8) << (2*a+1))
    matched=(masks==0).any(1)
    rescue=np.stack([(masks==(1<<i)).any(1)&~matched for i in range(6)],axis=1)
    n=rescue.sum(1)
    out=dict(availability=float(matched.mean()),missing=float((~matched).mean()),
             unique_single=float((n==1).mean()),alternative_single=float((n>=2).mean()),
             no_single=float((~matched&(n==0)).mean()))
    for i,k in enumerate(AX):
        out["rescue_"+k]=float(rescue[:,i].mean())
        out["unique_"+k]=float((rescue[:,i]&(n==1)).mean())
    assert abs(out["missing"]-out["unique_single"]-out["alternative_single"]-out["no_single"])<1e-12
    assert abs(out["unique_single"]-sum(out["unique_"+k] for k in AX))<1e-12
    return out
def selftest():
    d=np.array([[[0.,0.,0.]],[[0.,2.,0.]],[[-2.,2.,0.]]])
    a=classify(d,1.)
    assert np.isclose(a["availability"],1/3) and np.isclose(a["unique_sst_upper"],1/3) and np.isclose(a["no_single"],1/3)
    a=classify(np.array([[[0.,2.,0.],[-2.,0.,0.]]]),1.)
    assert a["alternative_single"]==1 and a["rescue_sst_upper"]==1 and a["rescue_sic_lower"]==1
    a=classify(np.array([[[0.,1.,0.]]]),1.);assert a["availability"]==1
def main(root,roster,models,old_dir,out,shard):
    selftest();out.mkdir(exist_ok=True,parents=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    b=b.merge(pd.read_csv(roster/"common_support.csv")[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108 and b.tile.is_unique
    wanted=set(json.loads((roster/"roster.json").read_text())["sets"]["expanded"])
    data={};inst={};base=None;valid=[]
    for p in sorted(models.iterdir()):
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert m in wanted and m not in data and rec["status"]=="EXECUTED"
        rr=json.loads((p/"radius_replay.json").read_text());assert rr["expanded_centers"]==34135 and rr["replayed_centers"]==8256
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as z:
            a={k:z[k] for k in ["sample_id","lat","lon","valid","mapping_km","past"]+["%s_%s"%(s,t) for s in SC for t in PER]}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(a[k],base[k]) for k in base)
        data[m]=a;inst[m]=rec["institution"];valid.append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=100))
    assert set(data)==wanted and len(data)==27 and len(set(inst.values()))==16
    common=np.logical_and.reduce(valid);assert len(common)==34135 and int(common.sum())==33711
    la,lo=base["lat"],base["lon"]
    entries=[]
    for t in b.itertuples():
        r=geo_radius(t.lat,t.lon,la,lo);near=(r>2)&(r<=100);domain=(r>2)&(r<=1000)
        n100=int((near&common).sum());ncap=int((domain&common).sum())
        if n100>=5 and ncap>=20 and n100/max(near.sum(),1)>=.8 and ncap/max(domain.sum(),1)>=.8:
            entries.append((int(t.tile),str(t.block),bool(t.recorded_any),np.flatnonzero(near[common])))
    assert len(entries)==1346 and sum(t[2] for t in entries)==108
    old=pd.read_csv(old_dir/"tile_transitions.csv.gz")
    keys=["tile","model","period","multiplier"]
    selected=sorted(wanted)[shard::3]
    assert set(old.model)==set(selected) and len(old)==1346*9*2*3
    rows=[]
    for m in selected:
        a={k:v[:,common,:].astype(float) for k,v in data[m].items() if k=="past" or k.startswith("ssp")}
        assert all(np.isfinite(v).all() and v.shape==(3,33711,3) for v in a.values())
        for t,block,recorded,q in entries:
            x=a["past"][:,q,:]
            for per in PER:
                for scenario in SC:
                    y=a[scenario+"_"+per][:,q,:]
                    delta=y-x
                    # keep calendar months separate; concatenate query rows only.
                    d=((y[:,:,None,:]-x[:,None,:,:]).transpose(0,2,1,3)/SCALE).reshape(-1,len(q),3)
                    signed={}
                    for i,k in enumerate(("sic","sst","sss")):
                        z=delta[:,:,i]
                        signed.update({"mean_"+k:float(z.mean()),"abs_"+k:float(np.abs(z).mean()),
                                       "positive_"+k:float((z>0).mean()),"negative_"+k:float((z<0).mean())})
                    for f in MULT:
                        row=classify(d,f)
                        rows.append(dict(tile=t,block=block,recorded=recorded,model=m,institution=inst[m],period=per,scenario=scenario,multiplier=f,**signed,**row))
        print("DIRECTIONAL_MODEL",m,len(rows),flush=True)
    d=pd.DataFrame(rows)
    assert len(d)==1346*9*2*2*3 and not d.duplicated(keys+["scenario"]).any()
    err=[]
    for sc,col in (("ssp245","a100_lo"),("ssp585","a100_hi")):
        j=d[d.scenario==sc].merge(old[keys+[col]],on=keys,validate="one_to_one")
        assert len(j)==len(old)
        err.append(float(np.abs(j.availability-j[col]).max()))
    assert max(err)<1e-8,err
    metrics=[k for k in d.columns if k not in keys+["scenario","block","recorded","institution"]]
    result=[];blocks=[]
    for cohort,z in (("all",d),("recorded",d[d.recorded])):
        grp=["model","institution","period","scenario","multiplier"]
        v=z.groupby(grp,as_index=False)[metrics].mean();v["cohort"]=cohort;result.append(v)
        v=z.groupby(grp+["block"],as_index=False)[metrics].mean();v["cohort"]=cohort;blocks.append(v)
    a=pd.concat(result,ignore_index=True);a.to_csv(out/"model_directional.csv",index=False)
    # Block-level summaries kept internal; no tile or centre arrays exported.
    pd.concat(blocks,ignore_index=True).to_csv(out/"block_directional.csv",index=False)
    report=dict(status="EXECUTED",shard=shard,models=selected,tiles=len(entries),recorded=108,common_centers=int(common.sum()),replay_error=max(err),n_rows=len(d),limits="Local physical constraint-relaxation only; no causal driver or biological forecast.")
    (out/"receipt.json").write_text(json.dumps(report,indent=2));print("DIRECTIONAL_SHARD",json.dumps(report),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:6]),int(sys.argv[6]))
