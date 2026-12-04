"""Regional context of compound analogue loss, frozen before regional readout.
Krumhardt et al. (2026) Fig.4 notebook, After_ms_revisions commit
2c0da80f032d7933b3e6093c255bc177125a2616, blob
074e046a8f5966335674c0b1513fd817aba9a5d2. Exact seven lat/lon boxes.
Our coastal anchors within those boxes, NOT author ocean-area averages.
Retain primary 27 CMIP6 models, same 1346 tiles/108 recorded, same geometry,
1000 km candidate radius; local 100 km reference. Do not truncate candidate
pool at box edge. Same-query SIC-only and SST+SSS-only diagnostics partition
strict three-axis regional absence. Not causal axis attribution or ToE.
No re-estimation of published ecosystem projections or claims of refugia.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT
from radius_budget_full_paired_fast import distances
from directional_joint_geographic import joint,selftest
REGIONS=[
 ("AP",-67,-62,-64,-53,False),("DML",-70,-65,12,30,False),
 ("Weddell",-80,-72,-55,-32,False),("Terre_Adelie",-67,-65,136,142,False),
 ("Ross",-78,-70,165,200,True),("AmBel",-75,-68,-120,-80,False),
 ("Prydz",-70,-65,65,85,False)]
SC=("ssp245","ssp585");PER=("2041-2060","2081-2100")
KEY=["tile","model","period","multiplier"]
def region(lat,lon):
    a=[]
    for label,lo,hi,l,r,east in REGIONS:
        z=lon%360 if east else (lon+180)%360-180
        if lo<lat<hi and l<z<r:a.append(label)
    assert len(a)<=1
    return a[0] if a else "outside"
def support(d,f,strict):
    # query x candidate x scaled climate axis, same calendar month.
    si=(np.abs(d[:,:,0])<=f+1e-10)
    ts=(np.abs(d[:,:,1:])<=f+1e-10).all(2)
    s=si.any(1);t=ts.any(1);j=(si&ts).any(1)
    assert np.array_equal(j,strict)
    out=dict(sic_only_avail=float(s.mean()),ts_only_avail=float(t.mean()),strict_avail=float(j.mean()),
        missing_sic_only=float((~s&t).mean()),missing_ts_only=float((s&~t).mean()),
        missing_both=float((~s&~t).mean()),separate_no_joint=float((s&t&~j).mean()))
    assert abs(1-sum(out[k] for k in ("strict_avail","missing_sic_only","missing_ts_only","missing_both","separate_no_joint")))<1e-12
    return out
def test():
    assert region(-75,179)=="Ross" and region(-75,-170)=="Ross"
    assert region(-70,20)=="outside" and region(-68,20)=="DML"
    x=np.array([[[0.,0.,0.],[3.,3.,0.]],[[0.,2.,0.],[2.,0.,0.]],[[2.,0.,0.],[2.,0.,0.]],[[0.,2.,0.],[0.,2.,0.]],[[2.,2.,0.],[2.,2.,0.]]])
    z=support(x,1.,np.array([True,False,False,False,False]));assert all(abs(z[k]-.2)<1e-12 for k in ("strict_avail","missing_sic_only","missing_ts_only","missing_both","separate_no_joint"))
def main(root,roster,models,old_dir,out,shard):
    test();selftest();out.mkdir(exist_ok=True,parents=True)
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
            a={k:z[k] for k in ["sample_id","lat","lon","valid","mapping_km","past"]+[s+"_"+t for s in SC for t in PER]}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(a[k],base[k]) for k in base)
        data[m]=a;inst[m]=rec["institution"];valid.append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=100))
    assert set(data)==wanted and len(data)==27 and len(set(inst.values()))==16
    common=np.logical_and.reduce(valid);assert len(common)==34135 and int(common.sum())==33711
    la,lo=base["lat"],base["lon"]
    ent=[];rad=[];geography=[]
    for t in b.itertuples():
        r=geo_radius(t.lat,t.lon,la,lo);near=(r>2)&(r<=100);domain=(r>2)&(r<=1000)
        n100=int((near&common).sum());ncap=int((domain&common).sum())
        if n100<5 or ncap<20 or n100/max(near.sum(),1)<.8 or ncap/max(domain.sum(),1)<.8:continue
        reg=region(t.lat,t.lon)
        geography.append(dict(tile=int(t.tile),block=str(t.block),recorded=bool(t.recorded_any),region=reg))
        if reg=="outside":continue
        q=np.flatnonzero(near[common]);c=np.flatnonzero(domain[common]);dd=r[common].copy();dd[~domain[common]]=np.inf
        ent.append((int(t.tile),str(t.block),bool(t.recorded_any),reg,q,c));rad.append(dd)
    geo=pd.DataFrame(geography);assert len(geo)==1346 and geo.recorded.sum()==108
    coverage=[]
    for reg,*_ in REGIONS:
        z=geo[geo.region==reg]
        coverage.append(dict(region=reg,n_tiles=len(z),n_blocks=int(z.block.nunique()),n_recorded=int(z.recorded.sum()),n_recorded_blocks=int(z[z.recorded].block.nunique())))
    print("KRUMHARDT_REGION_SUPPORT",json.dumps(coverage),flush=True)
    assert len(ent)>0
    rad=np.stack(rad);flatq=np.concatenate([x[4] for x in ent]);flattile=np.repeat(np.arange(len(ent)),[len(x[4]) for x in ent]);ends=np.r_[0,np.cumsum([len(x[4]) for x in ent])]
    selected=sorted(wanted)[shard::3]
    old=pd.read_csv(old_dir/"tile_transitions.csv.gz")
    assert set(old.model)==set(selected) and len(old)==1346*9*2*3
    old=old[old.tile.isin([x[0] for x in ent])].copy()
    rows=[]
    for m in selected:
        a={k:v[:,common,:].astype(float) for k,v in data[m].items() if k=="past" or k.startswith("ssp")}
        assert all(np.isfinite(v).all() and v.shape==(3,33711,3) for v in a.values())
        for per in PER:
            for sc in SC:
                future=a[sc+"_"+per]
                ds=np.stack([distances(a["past"][j],future[j],flatq,flattile,rad) for j in range(3)])
                for ti,(tile,block,rec,reg,q,c) in enumerate(ent):
                    x=a["past"][:,q,:];y=future[:,q,:]
                    local=((y[:,:,None,:]-x[:,None,:,:]).transpose(0,2,1,3)/SCALE).reshape(-1,len(q),3)
                    wide=((future[:,c,None,:]-x[:,None,:,:]).transpose(0,2,1,3)/SCALE).reshape(-1,len(c),3)
                    for fi,factor in enumerate(MULT):
                        dd=ds[:,fi,ends[ti]:ends[ti+1]].ravel()
                        row=joint(local,factor,dd)
                        e=support(wide,factor,dd<=1000)
                        assert abs(row["a1000"]-e["strict_avail"])<1e-12
                        e100=support(local,factor,dd<=100)
                        # retain explicit marginal diagnostics for local and wider domains.
                        e.update({"local_"+k:v for k,v in e100.items()})
                        rows.append(dict(tile=tile,block=block,recorded=rec,region=reg,model=m,institution=inst[m],period=per,scenario=sc,multiplier=factor,**row,**e))
        print("KRUMHARDT_MODEL_DONE",m,len(rows),flush=True)
    d=pd.DataFrame(rows)
    assert len(d)==len(ent)*9*2*2*3 and not d.duplicated(KEY+["scenario"]).any()
    err=[]
    for sc,side in (("ssp245","lo"),("ssp585","hi")):
        cols=["a100_"+side,"a300_"+side,"wide_"+side]
        z=d[d.scenario==sc].merge(old[KEY+cols],on=KEY,validate="one_to_one")
        assert len(z)==len(old)
        err.extend(float(np.abs(z[a]-z[b]).max()) for a,b in zip(("availability","a300","a1000"),cols))
    assert max(err)<1e-8,err
    metrics=[k for k in d if k not in KEY+["scenario","block","recorded","institution","region"]]
    model=[];block=[]
    for cohort,z in (("all",d),("recorded",d[d.recorded])):
        grp=["model","institution","period","scenario","multiplier","region"]
        for target,g in ((model,grp),(block,grp+["block"])):
            v=z.groupby(g,as_index=False)[metrics].mean();v["cohort"]=cohort;target.append(v)
    pd.concat(model,ignore_index=True).to_csv(out/"region_model.csv",index=False)
    pd.concat(block,ignore_index=True).to_csv(out/"region_block.csv",index=False)
    receipt=dict(status="EXECUTED",shard=shard,models=selected,tiles_in_boxes=len(ent),full_tiles=1346,coverage=coverage,
        max_replay_error=max(err),n_rows=len(d),limits="Coastal anchors inside author boxes. Different model/season/baseline/endpoint from published emergence. Search domain extends across box edges. No biological refugia inference.")
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False))
    print("KRUMHARDT_REGION_SHARD",json.dumps(receipt),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:6]),int(sys.argv[6]))
