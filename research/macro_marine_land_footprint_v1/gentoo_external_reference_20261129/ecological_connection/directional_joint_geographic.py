"""Same-query joint physical obstruction and geographic recoverability.
Follow-up to local directional diagnostic (run 47201835409, aggregate 47205080212).
Frozen after local single-bound summary but before joint outcomes. All 27
models, same 1346/108 tiles, months, thresholds, periods and scenarios.
Determine the minimum number of signed bounds (0,1,2,3) any local candidate
violates. Count all minimal signed patterns and unique minimal patterns,
not additive causal shares. For each same historical query, cross-classify
minimum local violations with exact strict analogue available within 300/
1000km or not. Never treat distance as swimming capacity or relaxed bounds
as adaptation. Replay all prior 100/300/1000 marginal availability and
model-level directional results before interpretation.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT
from radius_budget_full_paired_fast import distances
from directional_local_obstruction import classify as old_classify
AX=("sic_lower","sic_upper","sst_lower","sst_upper","sss_lower","sss_upper")
SC=("ssp245","ssp585")
PER=("2041-2060","2081-2100")
BITS=np.array([i.bit_count() for i in range(64)],np.uint8)
PATTERNS=[m for m in range(1,64) if BITS[m]>=2 and all(m&(3<<(2*a))!=(3<<(2*a)) for a in range(3))]
def pattern(m):return "__".join(AX[i] for i in range(6) if m&(1<<i))
def joint(d,f,dist):
    masks=np.zeros(d.shape[:2],np.uint8)
    for a in range(3):
        masks|=((d[:,:,a]<-f-1e-10).astype(np.uint8) << (2*a))
        masks|=((d[:,:,a]>f+1e-10).astype(np.uint8) << (2*a+1))
    mins=BITS[masks].min(axis=1)
    assert np.array_equal(mins==0,dist<=100),"local exact query replay"
    row=old_classify(d,f)
    assert abs(row["no_single"]-(mins>=2).mean())<1e-12
    row["a300"]=float((dist<=300).mean());row["a1000"]=float((dist<=1000).mean())
    for k in range(4):
        g=mins==k
        row["min"+str(k)]=float(g.mean())
        row["min"+str(k)+"_within1000"]=float((g&(dist<=1000)).mean())
        row["min"+str(k)+"_beyond1000"]=float((g&(dist>1000)).mean())
        assert abs(row["min"+str(k)]-row["min"+str(k)+"_within1000"]-row["min"+str(k)+"_beyond1000"])<1e-12
    row["compound_recovered1000"]=float(((mins>=2)&(dist<=1000)).mean())
    row["compound_unmatched1000"]=float(((mins>=2)&(dist>1000)).mean())
    assert abs(row["no_single"]-row["compound_recovered1000"]-row["compound_unmatched1000"])<1e-12
    assert abs(1-sum(row["min"+str(k)] for k in range(4)))<1e-12
    assert abs(row["a1000"]-sum(row["min"+str(k)+"_within1000"] for k in range(4)))<1e-12
    # Count distinct exact minimal masks, not numbers of candidate locations.
    hit=np.stack([(mins==BITS[m])&(masks==m).any(axis=1) for m in PATTERNS],axis=1)
    n=hit.sum(axis=1)
    assert np.array_equal(n>0,mins>=2)
    for k in (2,3):
        row["min"+str(k)+"_unique_pattern"]=float(((mins==k)&(n==1)).mean())
        row["min"+str(k)+"_alternative_patterns"]=float(((mins==k)&(n>1)).mean())
    for h,m in enumerate(PATTERNS):
        row["minimal_any_"+pattern(m)]=float(hit[:,h].mean())
        row["minimal_unique_"+pattern(m)]=float((hit[:,h]&(n==1)).mean())
    for k in (2,3):
        assert abs(row["min"+str(k)+"_unique_pattern"]-sum(row["minimal_unique_"+pattern(m)] for m in PATTERNS if BITS[m]==k))<1e-12
    return row
def selftest():
    d=np.array([[[0.,0.,0.]],[[0.,2.,0.]],[[-2.,2.,0.]],[[0.,2.,-2.]],[[2.,2.,-2.]]])
    a=joint(d,1.,np.array([20.,200.,np.inf,900.,np.inf]))
    assert np.isclose(a["min2"],.4) and np.isclose(a["min3"],.2)
    assert np.isclose(a["minimal_unique_sst_upper__sss_lower"],.2)
    assert np.isclose(a["compound_recovered1000"],.2) and np.isclose(a["compound_unmatched1000"],.4)
    d=np.array([[[0.,2.,-2.],[-2.,2.,0.]]])
    a=joint(d,1.,np.array([400.]))
    assert a["min2_alternative_patterns"]==1 and a["minimal_any_sst_upper__sss_lower"]==1
def main(root,roster,models,old_dir,directional,out,shard):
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
    entries=[];rad=[]
    for t in b.itertuples():
        r=geo_radius(t.lat,t.lon,la,lo);near=(r>2)&(r<=100);domain=(r>2)&(r<=1000)
        n100=int((near&common).sum());ncap=int((domain&common).sum())
        if n100>=5 and ncap>=20 and n100/max(near.sum(),1)>=.8 and ncap/max(domain.sum(),1)>=.8:
            q=np.flatnonzero(near[common]);dd=r[common].copy();dd[~domain[common]]=np.inf
            entries.append((int(t.tile),str(t.block),bool(t.recorded_any),q));rad.append(dd)
    assert len(entries)==1346 and sum(t[2] for t in entries)==108
    rad=np.stack(rad);flatq=np.concatenate([v[3] for v in entries])
    flattile=np.repeat(np.arange(len(entries)),[len(v[3]) for v in entries])
    ends=np.r_[0,np.cumsum([len(v[3]) for v in entries])]
    old=pd.read_csv(old_dir/"tile_transitions.csv.gz")
    keys=["tile","model","period","multiplier"]
    selected=sorted(wanted)[shard::3]
    assert set(old.model)==set(selected) and len(old)==1346*9*2*3
    rows=[]
    for m in selected:
        a={k:v[:,common,:].astype(float) for k,v in data[m].items() if k=="past" or k.startswith("ssp")}
        assert all(np.isfinite(v).all() and v.shape==(3,33711,3) for v in a.values())
        for per in PER:
            for scenario in SC:
                yfull=a[scenario+"_"+per]
                dist=np.stack([distances(a["past"][j],yfull[j],flatq,flattile,rad) for j in range(3)])
                for ti,(t,block,recorded,q) in enumerate(entries):
                    x=a["past"][:,q,:];y=yfull[:,q,:]
                    d=((y[:,:,None,:]-x[:,None,:,:]).transpose(0,2,1,3)/SCALE).reshape(-1,len(q),3)
                    for fi,f in enumerate(MULT):
                        dd=dist[:,fi,ends[ti]:ends[ti+1]].ravel()
                        row=joint(d,f,dd)
                        rows.append(dict(tile=t,block=block,recorded=recorded,model=m,institution=inst[m],period=per,scenario=scenario,multiplier=f,**row))
        print("JOINT_MODEL",m,len(rows),flush=True)
    d=pd.DataFrame(rows)
    assert len(d)==1346*9*2*2*3 and not d.duplicated(keys+["scenario"]).any()
    err=[]
    for sc,side in (("ssp245","lo"),("ssp585","hi")):
        cols=["a100_"+side,"a300_"+side,"wide_"+side]
        j=d[d.scenario==sc].merge(old[keys+cols],on=keys,validate="one_to_one")
        assert len(j)==len(old)
        err.extend(float(np.abs(j[a]-j[b]).max()) for a,b in zip(("availability","a300","a1000"),cols))
    assert max(err)<1e-8,err
    metrics=[k for k in d.columns if k not in keys+["scenario","block","recorded","institution"]]
    result=[];blocks=[]
    for cohort,z in (("all",d),("recorded",d[d.recorded])):
        grp=["model","institution","period","scenario","multiplier"]
        v=z.groupby(grp,as_index=False)[metrics].mean();v["cohort"]=cohort;result.append(v)
        v=z.groupby(grp+["block"],as_index=False)[metrics].mean();v["cohort"]=cohort;blocks.append(v)
    a=pd.concat(result,ignore_index=True);a.to_csv(out/"model_joint.csv",index=False)
    # Replay common model-level signed diagnostics (same weights as prior run).
    prev=pd.read_csv(directional/"model_directional.csv")
    k=["model","institution","period","scenario","multiplier","cohort"]
    cols=[x for x in prev if x in a and x not in k]
    jj=a.merge(prev[k+cols],on=k,suffixes=("","_old"),validate="one_to_one")
    assert len(jj)==len(a)==len(prev) and "no_single" in cols
    signed_error=max(float(np.abs(jj[x]-jj[x+"_old"]).max()) for x in cols)
    assert signed_error<1e-8,signed_error
    # Block-level summaries kept internal; no tile or centre arrays exported.
    pd.concat(blocks,ignore_index=True).to_csv(out/"block_joint.csv",index=False)
    report=dict(status="EXECUTED",shard=shard,models=selected,tiles=len(entries),recorded=108,common_centers=int(common.sum()),replay_error=max(err),signed_replay_error=signed_error,n_rows=len(d),limits="Joint local physical constraint relaxation and strict geographic analogue recovery; no causal driver or biological forecast.")
    (out/"receipt.json").write_text(json.dumps(report,indent=2));print("JOINT_SHARD",json.dumps(report),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:7]),int(sys.argv[7]))
