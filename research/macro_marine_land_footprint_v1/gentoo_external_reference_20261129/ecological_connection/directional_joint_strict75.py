"""Strict native mapping sensitivity for compound obstruction + geographic recovery.
Frozen after primary100 results; no new climate thresholds. Both cutoffs use
the same 1124 coastal tiles (77 recorded, 54/10 blocks) eligible at 75 km.
Their valid reference/candidate center sets differ: not a pure remapping or
cross-cutoff same-query comparison. Within each cutoff use the same historical
queries for both scenarios. Verify 100/300/1000 strict availability against
existing independently verified paired artifacts on every shared tile.
All 27 models, both periods, all three scales. No biological inference.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT
from radius_budget_full_paired_fast import distances
from directional_joint_geographic import joint,selftest
SC=("ssp245","ssp585")
PER=("2041-2060","2081-2100")
KEY=["tile","model","period","multiplier"]
def main(root,roster,models,primary,strict,out,shard):
    selftest();out.mkdir(exist_ok=True,parents=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    b=b.merge(pd.read_csv(roster/"common_support.csv")[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108 and b.tile.is_unique
    wanted=set(json.loads((roster/"roster.json").read_text())["sets"]["expanded"])
    data={};inst={};base=None;valid={100:[],75:[]}
    for p in sorted(models.iterdir()):
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert m in wanted and m not in data and rec["status"]=="EXECUTED"
        rr=json.loads((p/"radius_replay.json").read_text());assert rr["expanded_centers"]==34135 and rr["replayed_centers"]==8256
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as z:
            a={k:z[k] for k in ["sample_id","lat","lon","valid","mapping_km","past"]+[s+"_"+t for s in SC for t in PER]}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(a[k],base[k]) for k in base)
        data[m]=a;inst[m]=rec["institution"]
        for cut in valid:valid[cut].append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=cut))
    assert set(data)==wanted and len(data)==27 and len(set(inst.values()))==16
    common={cut:np.logical_and.reduce(v) for cut,v in valid.items()}
    assert len(common[100])==34135 and int(common[100].sum())==33711 and int(common[75].sum())==33476
    assert np.all(~common[75]|common[100])
    la,lo=base["lat"],base["lon"]
    eligible={100:set(),75:set()};entries={100:[],75:[]};rad={100:[],75:[]}
    support=[]
    for t in b.itertuples():
        r=geo_radius(t.lat,t.lon,la,lo);near=(r>2)&(r<=100);domain=(r>2)&(r<=1000)
        for cut,c in common.items():
            n100=int((near&c).sum());ncap=int((domain&c).sum())
            if n100>=5 and ncap>=20 and n100/max(near.sum(),1)>=.8 and ncap/max(domain.sum(),1)>=.8:eligible[cut].add(int(t.tile))
        if int(t.tile) not in eligible[75]:continue
        assert int(t.tile) in eligible[100]
        for cut,c in common.items():
            q=np.flatnonzero(near[c]);dd=r[c].copy();dd[~domain[c]]=np.inf
            entries[cut].append((int(t.tile),str(t.block),bool(t.recorded_any),q));rad[cut].append(dd)
            support.append(dict(tile=int(t.tile),cutoff=cut,n100=len(q),n1000=int(np.isfinite(dd).sum())))
    assert len(eligible[100])==1346 and len(eligible[75])==1124 and eligible[75]<=eligible[100]
    for cut in common:
        assert len(entries[cut])==1124 and sum(t[2] for t in entries[cut])==77
        assert len(set(t[1] for t in entries[cut]))==54 and len(set(t[1] for t in entries[cut] if t[2]))==10
    assert [(t,b,r) for t,b,r,q in entries[100]]==[(t,b,r) for t,b,r,q in entries[75]]
    selected=sorted(wanted)[shard::3]
    old={100:pd.read_csv(primary/"tile_transitions.csv.gz"),75:pd.read_csv(strict/"tile_transitions.csv.gz")}
    for cut in common:
        assert set(old[cut].model)==set(selected) and set(old[cut].tile)==eligible[cut]
        assert len(old[cut])==len(eligible[cut])*9*2*3
        old[cut]=old[cut][old[cut].tile.isin(eligible[75])]
        assert len(old[cut])==1124*9*2*3
    allmodel=[];allblock=[];errors={}
    for cut,c in common.items():
        rr=np.stack(rad[cut]);ent=entries[cut]
        flatq=np.concatenate([v[3] for v in ent]);flattile=np.repeat(np.arange(len(ent)),[len(v[3]) for v in ent])
        ends=np.r_[0,np.cumsum([len(v[3]) for v in ent])]
        rows=[]
        for m in selected:
            a={k:v[:,c,:].astype(float) for k,v in data[m].items() if k=="past" or k.startswith("ssp")}
            assert all(np.isfinite(v).all() and v.shape==(3,int(c.sum()),3) for v in a.values())
            for per in PER:
                for sc in SC:
                    yfull=a[sc+"_"+per]
                    ds=np.stack([distances(a["past"][j],yfull[j],flatq,flattile,rr) for j in range(3)])
                    for ti,(t,block,recorded,q) in enumerate(ent):
                        x=a["past"][:,q,:];y=yfull[:,q,:]
                        d=((y[:,:,None,:]-x[:,None,:,:]).transpose(0,2,1,3)/SCALE).reshape(-1,len(q),3)
                        for fi,f in enumerate(MULT):
                            row=joint(d,f,ds[:,fi,ends[ti]:ends[ti+1]].ravel())
                            rows.append(dict(tile=t,block=block,recorded=recorded,model=m,institution=inst[m],period=per,scenario=sc,multiplier=f,**row))
            print("STRICT_JOINT_MODEL",cut,m,len(rows),flush=True)
        d=pd.DataFrame(rows)
        assert len(d)==1124*9*2*2*3 and not d.duplicated(KEY+["scenario"]).any()
        err=[]
        for sc,side in (("ssp245","lo"),("ssp585","hi")):
            cols=["a100_"+side,"a300_"+side,"wide_"+side]
            z=d[d.scenario==sc].merge(old[cut][KEY+cols],on=KEY,validate="one_to_one")
            assert len(z)==len(old[cut])
            err.extend(float(np.abs(z[a]-z[b]).max()) for a,b in zip(("availability","a300","a1000"),cols))
        assert max(err)<1e-8,err
        errors[str(cut)]=max(err)
        metrics=[k for k in d if k not in KEY+["scenario","block","recorded","institution"]]
        for cohort,z in (("all",d),("recorded",d[d.recorded])):
            grp=["model","institution","period","scenario","multiplier"]
            for target,g in ((allmodel,grp),(allblock,grp+["block"])):
                v=z.groupby(g,as_index=False)[metrics].mean();v["cohort"]=cohort;v["cutoff"]=cut;target.append(v)
        del d,rows,rr
    pd.concat(allmodel,ignore_index=True).to_csv(out/"model_strict_joint.csv",index=False)
    pd.concat(allblock,ignore_index=True).to_csv(out/"block_strict_joint.csv",index=False)
    receipt=dict(status="EXECUTED",shard=shard,models=selected,tiles=1124,recorded=77,blocks=54,recorded_blocks=10,
                 centers={str(k):int(v.sum()) for k,v in common.items()},max_replay_error=errors,n_rows=1124*9*2*2*3*2,
                 limits="Same coastal tiles, cutoff-specific valid centers. Physical matching diagnostics only.")
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False))
    print("STRICT_JOINT_SHARD",json.dumps(receipt),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:7]),int(sys.argv[7]))
