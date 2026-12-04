"""Exact same-query signed minimum-class × geographic recovery, AP and Ross.
Frozen follow-up in SIGNED_PATTERN_RECOVERY_GATE_20261204.md.
"""
import sys,json
from pathlib import Path
import numpy as np,pandas as pd

AX=("sic_lower","sic_upper","sst_lower","sst_upper","sss_lower","sss_upper")
BITS=np.array([i.bit_count() for i in range(64)],np.uint8)
VALID=[m for m in range(1,64) if all(m&(3<<(2*a))!=(3<<(2*a)) for a in range(3))]
def pattern(m):return "__".join(AX[i] for i in range(6) if m&(1<<i))
CLASSES=[("strict",0)]+[(pattern(m),int(BITS[m])) for m in VALID]+[(f"alternative{k}",k) for k in (1,2,3)]
assert len(CLASSES)==30
RADII=(100,300,1000)
G=["cohort","region","period","scenario","multiplier"]
K=G+["model","institution"]
MET=[f"{c}__{x}" for c,k in CLASSES for x in ("mass","r100","r300","r1000")]
EPS=1e-10
def classify_patterns(d,f,dist):
    masks=np.zeros(d.shape[:2],np.uint8)
    for a in range(3):
        masks|=((d[:,:,a]<-f-1e-10).astype(np.uint8)<<(2*a))
        masks|=((d[:,:,a]>f+1e-10).astype(np.uint8)<<(2*a+1))
    mins=BITS[masks].min(axis=1)
    hit=np.stack([(mins==BITS[m])&(masks==m).any(axis=1) for m in VALID],axis=1)
    n=hit.sum(1)
    assert np.array_equal(n>0,mins>0)
    groups=[mins==0]+[hit[:,i]&(n==1) for i in range(len(VALID))]+[(mins==k)&(n>1) for k in (1,2,3)]
    assert np.all(np.stack(groups).sum(0)==1)
    assert np.array_equal(mins==0,dist<=100)
    row=dict(availability=float((dist<=100).mean()),a300=float((dist<=300).mean()),a1000=float((dist<=1000).mean()))
    for (c,k),g in zip(CLASSES,groups,strict=True):
        row[c+"__mass"]=float(g.mean())
        for r in RADII: row[c+f"__r{r}"]=float((g&(dist<=r)).mean())
    return row

def selftest():
    d=np.array([[[0,0,0],[3,3,3]],[[0,2,0],[0,2,0]],[[0,2,0],[-2,0,0]],[[0,2,-2],[0,2,-2]],[[0,2,-2],[-2,2,0]],[[-2,2,-2],[-2,2,-2]],[[-2,2,-2],[2,2,-2]],[[0,1,0],[3,3,3]]],float)
    r=classify_patterns(d,1.,np.array([100,300,1000,1000,np.inf,1000,np.inf,20.]))
    for c in ("sst_upper","alternative1","sst_upper__sss_lower","alternative2","sic_lower__sst_upper__sss_lower","alternative3"):
        assert r[c+"__mass"]==1/8,c
    assert r["strict__mass"]==2/8 and r["sst_upper__r300"]==1/8 and r["alternative1__r300"]==0
    assert r["alternative1__r1000"]==1/8 and r["alternative2__r1000"]==0
    assert r["sic_lower__sst_upper__sss_lower__r1000"]==1/8
    assert sum(r[c+"__r1000"] for c,k in CLASSES)==r["a1000"]

def replay(a,old,block):
    keys=K+(["block"] if block else [])
    old=old[old.region.isin(["AP","Ross"])]
    assert not a.duplicated(keys).any() and not old.duplicated(keys).any()
    d=a.merge(old,on=keys,validate="one_to_one",suffixes=("","_old"))
    assert len(d)==len(a)==len(old)
    errs=[]
    def eq(v,w):
        e=float(np.abs(v-w).max());assert e<EPS,e;errs.append(e)
    for r,v in [(100,"availability"),(300,"a300"),(1000,"a1000")]:
        eq(d[v],d[v+"_old"])
        eq(sum(d[c+f"__r{r}"] for c,k in CLASSES),d[v])
    eq(sum(d[c+"__mass"] for c,k in CLASSES),1.)
    for c,k in CLASSES:
        if c=="strict":v="availability_old"
        elif c=="alternative1":v="alternative_single"
        elif c.startswith("alternative"):v=f"min{k}_alternative_patterns"
        elif k==1:v="unique_"+c
        else:v="minimal_unique_"+c
        eq(d[c+"__mass"],d[v])
        assert (d[c+"__r100"]<=d[c+"__r300"]+EPS).all() and (d[c+"__r300"]<=d[c+"__r1000"]+EPS).all() and (d[c+"__r1000"]<=d[c+"__mass"]+EPS).all()
    for k in range(4):
        eq(sum(d[c+"__mass"] for c,i in CLASSES if i==k),d[f"min{k}"])
        eq(sum(d[c+"__r1000"] for c,i in CLASSES if i==k),d[f"min{k}_within1000"])
    return max(errs)

def shard_main(root,roster,models,old_dir,prior,out,shard):
    from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT
    from radius_budget_full_paired_fast import distances
    from krumhardt_region_joint_comparison import region,REGIONS,SC,PER,KEY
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
        if reg not in ("AP","Ross"):continue
        q=np.flatnonzero(near[common]);c=np.flatnonzero(domain[common]);dd=r[common].copy();dd[~domain[common]]=np.inf
        ent.append((int(t.tile),str(t.block),bool(t.recorded_any),reg,q,c));rad.append(dd)
    geo=pd.DataFrame(geography);assert len(geo)==1346 and geo.recorded.sum()==108
    coverage=[]
    for reg,*_ in REGIONS:
        z=geo[geo.region==reg]
        coverage.append(dict(region=reg,n_tiles=len(z),n_blocks=int(z.block.nunique()),n_recorded=int(z.recorded.sum()),n_recorded_blocks=int(z[z.recorded].block.nunique())))
    print("KRUMHARDT_REGION_SUPPORT",json.dumps(coverage),flush=True)
    assert len(ent)==566 and sum(x[2] for x in ent)==66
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
                    for fi,factor in enumerate(MULT):
                        dd=ds[:,fi,ends[ti]:ends[ti+1]].ravel()
                        row=classify_patterns(local,factor,dd)
                        rows.append(dict(tile=tile,block=block,recorded=rec,region=reg,model=m,institution=inst[m],period=per,scenario=sc,multiplier=factor,**row))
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
    a=pd.concat(model,ignore_index=True); b=pd.concat(block,ignore_index=True)
    replay_error=max(replay(a,pd.read_csv(prior/"region_model.csv"),False),replay(b,pd.read_csv(prior/"region_block.csv",dtype={"block":str}),True))
    a.to_csv(out/"pattern_model.csv",index=False);b.to_csv(out/"pattern_block.csv",index=False)
    receipt=dict(status="EXECUTED",shard=shard,models=selected,tiles=566,recorded=66,coverage=coverage,
                 max_radius_replay_error=max(err),max_pattern_replay_error=replay_error,n_rows=len(d),
                 limits="Physical conditional recovery by unique minimum signed class, not biological response.")
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False))
    print("SIGNED_PATTERN_SHARD",json.dumps(receipt),flush=True)

def aggregate(root,out):
    out.mkdir(exist_ok=True,parents=True);ms=[];bs=[];receipts=[]
    for i in range(3):
        p=root/f"signed-pattern-shard-{i}"
        r=json.loads((p/"receipt.json").read_text());assert r["status"]=="EXECUTED" and r["shard"]==i and r["max_pattern_replay_error"]<EPS and r["max_radius_replay_error"]<EPS
        assert len(r["models"])==9 and r["tiles"]==566 and r["recorded"]==66
        a=pd.read_csv(p/"pattern_model.csv");b=pd.read_csv(p/"pattern_block.csv",dtype={"block":str})
        assert set(a.model)==set(b.model)==set(r["models"])
        ms.append(a);bs.append(b);receipts.append(r)
    m=pd.concat(ms,ignore_index=True);b=pd.concat(bs,ignore_index=True)
    assert m.model.nunique()==27 and m.institution.nunique()==16 and not m.duplicated(K).any() and not b.duplicated(K+["block"]).any()
    assert m.groupby(G).size().eq(27).all()
    frames={"tile_model":m[K+MET],"block_model":b.groupby(K,as_index=False)[MET].mean(),"tile_institution":m.groupby(G+["institution"],as_index=False)[MET].mean()}
    summaries=[];contrasts=[]
    for weight,t in frames.items():
        a=t.groupby(G,as_index=False)[MET].mean()
        group=[k for k in G if k!="region"];unit="institution" if weight=="tile_institution" else "model"
        idx=group+[unit]
        ap=t[t.region=="AP"].set_index(idx).sort_index();ro=t[t.region=="Ross"].set_index(idx).sort_index();assert ap.index.equals(ro.index)
        for c,k in CLASSES:
            mc=c+"__mass";rcol=c+"__r1000"
            x=a[G+[mc,c+"__r100",c+"__r300",rcol]].copy();x.columns=G+["mass","within100","within300","within1000"]
            x["pattern"]=c;x["K"]=k;x["weight"]=weight
            for r in RADII:x[f"recovery{r}"]=x[f"within{r}"]/x.mass.replace(0,np.nan)
            summaries.append(x)
            q=ap[rcol]/ap[mc].replace(0,np.nan)-ro[rcol]/ro[mc].replace(0,np.nan)
            for lab,dd in q.groupby(level=group):
                d=dd.dropna();pos=int((d>EPS).sum());neg=int((d<-EPS).sum())
                contrasts.append(dict(zip(group,lab),pattern=c,K=k,weight=weight,n_defined=len(d),positive=pos,negative=neg,tied=len(d)-pos-neg))
    a=pd.concat(summaries,ignore_index=True);counts=pd.DataFrame(contrasts)
    # Positive-mass block support counts across all 27 models; identical in all weighting variants.
    supports=[]
    for c,k in CLASSES:
        x=b.groupby(G+["block"],as_index=False)[c+"__mass"].max()
        x["positive"]=x[c+"__mass"]>0
        s=x.groupby(G,as_index=False).positive.sum().rename(columns={"positive":"positive_blocks"})
        s["pattern"]=c;supports.append(s)
    a=a.merge(pd.concat(supports,ignore_index=True),on=G+["pattern"],validate="many_to_one")
    keys=[k for k in G if k!="region"]+["pattern","K","weight"]
    ap=a[a.region=="AP"].set_index(keys).sort_index();ro=a[a.region=="Ross"].set_index(keys).sort_index()
    assert ap.index.equals(ro.index)
    comp=pd.DataFrame({"AP_mass":ap.mass,"Ross_mass":ro.mass,"AP_recovery1000":ap.recovery1000,"Ross_recovery1000":ro.recovery1000,"AP_blocks":ap.positive_blocks,"Ross_blocks":ro.positive_blocks})
    comp["AP_minus_Ross_recovery_pp"]=100*(comp.AP_recovery1000-comp.Ross_recovery1000)
    comp=comp.reset_index().merge(counts,on=keys,validate="one_to_one")
    comp["support_status"]=np.where((comp.weight!="tile_model")|(comp.multiplier!=1),"SENSITIVITY_ONLY",np.where((comp.AP_mass>=.01)&(comp.Ross_mass>=.01)&(comp.n_defined>=18)&(comp.AP_blocks>=2)&(comp.Ross_blocks>=2),"DESCRIPTIVE_SUPPORT","LIMITED"))
    assert len(a)==4320 and len(comp)==2160
    a.to_csv(out/"pattern_summary.csv",index=False);comp.to_csv(out/"pattern_comparison.csv",index=False)
    m.to_csv(out/"pattern_model.csv",index=False);b.to_csv(out/"pattern_block.csv",index=False)
    focus=comp[(comp.cohort=="recorded")&(comp.period=="2081-2100")&(comp.scenario=="ssp585")&(comp.multiplier==1)&(comp.weight=="tile_model")]
    for x in focus.to_dict("records"):
        print("SIGNED_PATTERN_PRIMARY",json.dumps({k:(None if pd.isna(v) else v) for k,v in x.items()},allow_nan=False),flush=True)
    target=comp[(comp.cohort=="recorded")&(comp.period=="2081-2100")&(comp.scenario=="ssp585")&comp.pattern.isin(["sst_upper__sss_lower","sic_lower__sst_upper__sss_lower"])]
    for label,x in target.groupby("pattern"):
        print("SIGNED_PATTERN_SENSITIVITY",json.dumps(dict(pattern=label,n_settings=len(x),defined=int(x.AP_minus_Ross_recovery_pp.notna().sum()),min_gap_pp=float(x.AP_minus_Ross_recovery_pp.min()),max_gap_pp=float(x.AP_minus_Ross_recovery_pp.max())),allow_nan=False),flush=True)
    receipt=dict(status="EXECUTED",models=27,institutions=16,summary_rows=len(a),comparison_rows=len(comp),max_pattern_replay_error=max(r["max_pattern_replay_error"] for r in receipts),max_radius_replay_error=max(r["max_radius_replay_error"] for r in receipts))
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False))
    print("SIGNED_PATTERN_AGGREGATE",json.dumps(receipt),flush=True)

if __name__=="__main__":
    if sys.argv[1]=="shard":shard_main(*map(Path,sys.argv[2:8]),int(sys.argv[8]))
    elif sys.argv[1]=="aggregate":aggregate(*map(Path,sys.argv[2:4]))
    elif sys.argv[1]=="selftest":selftest();print("SIGNED_PATTERN_SELFTEST_OK")
    else:raise ValueError(sys.argv[1])
