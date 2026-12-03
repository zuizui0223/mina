"""All-subset climate-analogue constraint decomposition (exploratory).
Frozen after full bidirectional readback, before subset outcomes.
Primary 100km native mapping cutoff, same 1334 tiles/108 recorded and 8148
marine centers. Both directions at 300km, historical split and both late
scenarios. Exact scales .5,1,2 and already frozen per-model historical Q95.
For each query, F(S)=1 if no single target cell satisfies all axes in S.
All seven nonempty subsets; F(empty)=0. Shapley decomposition of F(full)
is an order-independent bookkeeping of joint matching constraints, not
causal drivers or physiological niche axes. Compare scenario differences
within each model, equal model/institution/block weighting. Negative change
in a contribution is allowed. Distinguish single-axis blockers from cases
where all axes individually match but their joint match is absent.
For single-axis failure, separate lower-than-target-range, higher-than-
target-range and interior gaps; direction labels refer to query climate.
Exact full-three-axis replay against completed bidirectional artifact on
all computed model/tile/period/direction/threshold rows. No new threshold
selection, no observational or biological inference.
"""
import sys,json,math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT

AXES=("sic","sst","sss")
SUBSETS=(1,2,4,3,5,6,7)
NAME={1:"sic",2:"sst",4:"sss",3:"sic_sst",5:"sic_sss",6:"sst_sss",7:"all"}
def distances(a,z,q,c):
    # Reduce identical native-mapped vectors without altering query weights.
    # All distances stay float64; one value per original local sample cell.
    out=[];lo=[];hi=[]
    for m in range(3):
        x=a[m,q]/SCALE;y=z[m,c]/SCALE
        xu,ix=np.unique(x,axis=0,return_inverse=True)
        yu=np.unique(y,axis=0)
        v=np.abs(xu[:,None,:]-yu[None,:,:])
        d=np.column_stack([v[:,:,0].min(1),v[:,:,1].min(1),v[:,:,2].min(1),
            np.maximum(v[:,:,0],v[:,:,1]).min(1),
            np.maximum(v[:,:,0],v[:,:,2]).min(1),
            np.maximum(v[:,:,1],v[:,:,2]).min(1),v.max(2).min(1)])
        out.append(d[ix]);lo.append(y.min(0)-x);hi.append(x-y.max(0))
    return np.concatenate(out),np.concatenate(lo),np.concatenate(hi)
def classify(d,lo,hi,f):
    hit=d>f+1e-10
    F={0:0.}|{k:float(hit[:,i].mean()) for i,k in enumerate(SUBSETS)}
    for k in SUBSETS:
        assert all(F[j]<=F[k]+1e-12 for j in F if j&k==j)
    phi={}
    for i,k in enumerate((1,2,4)):
        others=[j for j in (1,2,4) if j!=k]
        a,b=others
        phi[k]=F[k]/3+(F[k|a]-F[a]+F[k|b]-F[b])/6+(F[7]-F[a|b])/3
    assert min(phi.values())>=-1e-12 and abs(sum(phi.values())-F[7])<1e-9
    single=hit[:,:3].any(1);joint=hit[:,6]&~single
    assert abs(float(single.mean()+joint.mean())-F[7])<1e-9
    rec={"fail_"+NAME[k]:v for k,v in F.items() if k}
    rec.update({"shapley_"+NAME[k]:v for k,v in phi.items()})
    rec.update(single_blocker=float(single.mean()),joint_only=float(joint.mean()))
    for i,k in enumerate((1,2,4)):
        below=lo[:,i]>f+1e-10;above=hi[:,i]>f+1e-10
        assert not (below&above).any() and not ((below|above)&~hit[:,i]).any()
        rec[NAME[k]+"_below_target"]=float(below.mean())
        rec[NAME[k]+"_above_target"]=float(above.mean())
        rec[NAME[k]+"_interior_gap"]=float((hit[:,i]&~below&~above).mean())
        rec["rescued_remove_"+NAME[k]]=F[7]-F[7^k]
        assert abs(rec[NAME[k]+"_below_target"]+rec[NAME[k]+"_above_target"]+rec[NAME[k]+"_interior_gap"]-F[k])<1e-9
    return rec
def main(root,roster,models,previous,paired,out,shard):
    out.mkdir(exist_ok=True,parents=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    frozen=json.loads((roster/"roster.json").read_text())
    data={};inst={};base=None;valid=[]
    for p in sorted(models.iterdir()):
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert m in frozen["sets"]["expanded"] and rec["status"]=="EXECUTED" and m not in data
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as x:a={k:x[k] for k in x.files}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(base[k],a[k]) for k in base)
        valid.append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=100))
        data[m]=a;inst[m]=rec["institution"]
    assert set(data)==set(frozen["sets"]["expanded"]) and len(data)==27
    common=np.logical_and.reduce(valid);assert int(common.sum())==8148
    la,lo=base["lat"],base["lon"];tree=cKDTree(native.xyz(la,lo));entries=[]
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(native.xyz([t.lat],[t.lon])[0],2*np.sin(320/6371.0088/2)),int)
        r=geo_radius(t.lat,t.lon,la[k],lo[k]);g=(r>2)&(r<=300);k,r=k[g],r[g]
        near=r<=100;ok=common[k];n100=int((near&ok).sum());n300=int(ok.sum())
        if n100>=5 and n300>=20 and n100/max(int(near.sum()),1)>=.8 and n300/max(len(k),1)>=.8:
            entries.append((int(t.tile),k[near&ok],k[ok]))
    old_support=pd.read_csv(previous/"common_tile_support.csv")
    assert set(x[0] for x in entries)==set(old_support.loc[old_support.eligible.astype(bool),"tile"])
    assert len(entries)==1334
    cal=pd.read_csv(paired/"historical_calibration.csv").set_index("model")
    assert set(cal.index)==set(data) and np.isfinite(cal.q95).all()
    wanted=sorted(data)[shard::3];assert len(wanted)==9
    rows=[]
    for m in wanted:
        a=data[m]
        scenarios=[("historical_split","2005-2014",a["early"],a["late"])]
        for exp in ("ssp245","ssp585"):
            period="2081-2100";scenarios.append((exp,period,a["past"],a[exp+"_"+period]))
        th=[(str(x),x) for x in MULT]+[("historical_Q95",float(cal.loc[m,"q95"]))]
        for tile,q,c in entries:
            for exp,period,past,future in scenarios:
                for direction,x,y in (("reverse",past,future),("forward",future,past)):
                    d,lo,hi=distances(x,y,q,c)
                    for label,f in th:
                        rows.append(dict(tile=tile,model=m,institution=inst[m],scenario=exp,period=period,direction=direction,threshold=label,threshold_value=f,**classify(d,lo,hi,f)))
        print("AXIS_MODEL",m,"rows",len(rows),flush=True)
    d=pd.DataFrame(rows)
    p=pd.read_csv(paired/"tile_bidirectional.csv",dtype={"threshold":str})
    p=p[p.model.isin(wanted)&p.period.isin(["2005-2014","2081-2100"])]
    keys=["tile","model","scenario","period","threshold"]
    p=p.melt(id_vars=keys,value_vars=["reverse_none300","forward_none300"],var_name="direction",value_name="expected")
    p["direction"]=p.direction.str.replace("_none300","",regex=False)
    x=d.merge(p,on=keys+["direction"],validate="one_to_one")
    assert len(x)==len(d)==len(p)==1334*9*3*2*4
    err=float(np.max(np.abs(x.fail_all-x.expected)));assert err<1e-9,err
    d.to_csv(out/"tile_axis_constraints.csv",index=False)
    cols=["tile","block","recorded_any","recorded_ADPE","recorded_CHPE","recorded_GEPE"]
    d=d.merge(b[cols],on="tile",validate="many_to_one")
    metrics=[k for k in d if k.startswith(("fail_","shapley_","rescued_remove_")) or k in ("single_blocker","joint_only") or k.endswith(("_below_target","_above_target","_interior_gap"))]
    summaries=[]
    for label,mask in [("all",np.ones(len(d),bool)),("recorded",d.recorded_any.astype(bool)),("ADPE",d.recorded_ADPE.astype(bool)),("CHPE",d.recorded_CHPE.astype(bool)),("GEPE",d.recorded_GEPE.astype(bool))]:
        a=d.loc[mask]
        for k,g in a.groupby(["model","institution","scenario","period","direction","threshold"]):
            row=dict(group=label,model=k[0],institution=k[1],scenario=k[2],period=k[3],direction=k[4],threshold=k[5],tiles=g.tile.nunique())
            row.update({v:float(g[v].mean()) for v in metrics})
            row.update({"block_"+v:float(g.groupby("block")[v].mean().mean()) for v in metrics})
            summaries.append(row)
    pd.DataFrame(summaries).to_csv(out/"model_axis_summary.csv",index=False)
    rec=dict(status="EXECUTED",shard=shard,models=wanted,tiles=len(entries),reverse_forward_replay_error=err,n_rows=len(d),limits="Constraint bookkeeping only, same diagnostic scales. Shapley allocates no-analogue indicator over axes under fixed domain; not physical causation or species physiology.")
    (out/"receipt.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("AXIS_SHARD_RESULT",json.dumps(rec),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:7]),int(sys.argv[7]))
