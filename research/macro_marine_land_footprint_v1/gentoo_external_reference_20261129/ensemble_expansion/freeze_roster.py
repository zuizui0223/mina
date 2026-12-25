"""Close availability roster and compute support and historical validation only.
All input ZIPs are digest-verified by workflow before use. No novelty outcomes."""
import argparse,hashlib,json,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from native_model_gate import frame,AXES,EXPS,YEARS,metrics
STRICT=["ACCESS-CM2","BCC-CSM2-MR","CESM2","CanESM5","CanESM5-CanOE","GFDL-CM4","GFDL-ESM4","HadGEM3-GC31-LL","MIROC-ES2L","MIROC6","MRI-ESM2-0","UKESM1-0-LL"]
OLD=STRICT[:3]
PINS={"ice":"9007f1d426d9fe2914782f7044d46fda8ec2f44c7ba6cac6cb55079e4de52f73","hydro":"b52f0f5f534690fc26b3dd95b8a9db14d840c462362040c3939ba6d06f8d013f"}
def checked_csv(root,stem,member):
    p=root/(stem+".zip");assert hashlib.sha256(p.read_bytes()).hexdigest()==PINS[stem]
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        names=[n for n in z.namelist() if Path(n).name==member];assert len(names)==1
        return pd.read_csv(z.open(names[0]))
def temporal_observations(root,b):
    ice=checked_csv(root,"ice","monthly_120.csv")
    hydro=checked_csv(root,"hydro","hydro_monthly.csv")
    keys=["tile","year","month"];years=list(range(1995,2015))
    def choose(t,columns):
        u=t.loc[t.tile.isin(b.tile)&t.year.isin(years)&t.month.isin([8,9,10,11]),keys+columns]
        assert len(u)==1401*80 and not u.duplicated(keys).any()
        return u
    d=choose(ice,["sic_pp"]).merge(choose(hydro,["sss","sst_C"]),on=keys,validate="one_to_one").sort_values(keys)
    x=d[["sic_pp","sss","sst_C"]].to_numpy(float).reshape(1401,20,4,3).mean(axis=2).transpose(1,0,2)
    assert np.isfinite(x).all()
    assert np.array_equal(d.tile.unique(),b.tile)
    assert np.allclose(x.mean(axis=0),b[[v+"_observed" for v in AXES]],atol=1e-8,rtol=0)
    return x
def inspect_model(folder,b):
    info=json.loads((folder/"receipt.json").read_text())
    assert info["status"]=="COMPLETE_ANNUAL_EXTRACTION"
    m=pd.read_csv(folder/"mapping.csv").sort_values("tile").reset_index(drop=True)
    assert np.array_equal(m.tile,b.tile) and np.array_equal(m.block,b.block)
    with np.load(folder/"annual_native.npz") as z:a={k:z[k] for k in z.files}
    cells=list(zip(a["grid_y"],a["grid_x"])); assert len(set(cells))==len(cells)
    lookup={c:i for i,c in enumerate(cells)};ix=[lookup[c] for c in zip(m.grid_y,m.grid_x)]
    hist=np.stack([a[v+"__historical"][:,ix] for v in AXES],axis=-1)
    ok=(m.distance_km.to_numpy()<=100)
    for e in EXPS:
        assert np.array_equal(a[e+"_years"],list(YEARS[e]))
        for v in AXES:
            assert a[v+"__"+e].shape==(len(YEARS[e]),len(cells))
            ok &= np.isfinite(a[v+"__"+e][:,ix]).all(axis=0)
    assert ok.sum()==info["complete_tiles"] and (ok&b.recorded_any).sum()==info["complete_recorded"]
    return info,m,a,hist,ok

def summary(mask,b):
    return dict(tiles=int(mask.sum()),tile_pct=float(100*mask.mean()),area_pct=float(100*b.rock_area_m2[mask].sum()/b.rock_area_m2.sum()),recorded=int((mask&b.recorded_any).sum()),blocks=int(b.block[mask].nunique()),species={s:int((mask&b["recorded_"+s].astype(bool)).sum()) for s in ("ADPE","CHPE","GEPE")})
def weighted_stats(a,c,w):
    w=np.asarray(w,float);w/=w.sum();d=a-c
    ac=a-w@a;cc=c-w@c;den=np.sqrt((w@(ac*ac))*(w@(cc*cc)))
    return dict(bias=float(w@d),mae=float(w@np.abs(d)),rmse=float(np.sqrt(w@(d*d))),spatial_r=float(w@(ac*cc)/den) if den>0 else None)
def weights(b,m,g):
    k=m.loc[g,["grid_y","grid_x"]].apply(tuple,axis=1);c=k.value_counts()
    bl=b.block[g];bc=bl.value_counts()
    return {"tile":np.ones(g.sum()),"rock_area":b.rock_area_m2[g].to_numpy(float),"equal_block":1/bl.map(bc).to_numpy(float),"equal_native_cell":1/k.map(c).to_numpy(float)}

def run(root,catalog,models,out):
    out.mkdir(parents=True,exist_ok=True)
    f,b=frame(root)
    roster=json.loads(catalog.read_text())["complete_models"]
    assert len(roster)==28 and set(STRICT)<=set(roster)
    accepted={};failed=[];log=[]
    for name in roster:
        orig=models/("expanded-native-"+name)
        fix=models/("equivalent-native-"+name)
        assert orig.exists(),name
        if name in STRICT:
            assert (orig/"receipt.json").exists() and not fix.exists()
            folder=orig;kind="strict"
        else:
            assert (orig/"failure.json").exists() and fix.exists(),name
            f0=json.loads((orig/"failure.json").read_text())
            assert f0["status"]=="GEOMETRY_HOLD"
            if not (fix/"receipt.json").exists():
                q=json.loads((fix/"failure.json").read_text())
                failed.append(dict(model=name,original_error=f0["error"],repair_status=q["status"],repair_error=q["error"]))
                continue
            folder=fix;kind="equivalent"
        info,m,a,hist,ok=inspect_model(folder,b)
        accepted[name]=dict(info=info,mapping=m,annual=a,hist=hist,ok=ok,folder=folder.name,kind=kind)
        log.append(dict(model=name,kind=kind,folder=folder.name,member=info["member"],institution=info["institution"],distinct_cells=info["geometry"]["distinct_cells"],median_distance_km=info["geometry"]["median_distance_km"],**summary(ok,b)))
    assert len(accepted)+len(failed)==28
    unresolved=[x for x in failed if x["repair_status"]!="GEOMETRY_HOLD"]
    if unresolved:
        print("UNRESOLVED_TECHNICAL",json.dumps(unresolved),flush=True)
    sets={"original3":OLD,"strict12":STRICT,"expanded":sorted(accepted)}
    masks={k:np.logical_and.reduce([accepted[m]["ok"] for m in names]) for k,names in sets.items()}
    assert masks["original3"].all()
    # Verify historical source complete values and exact 1995-2014 climatology.
    obs_status="NOT_CHECKED";obs=None
    if all((root/(stem+".zip")).exists() for stem in PINS):
        obs=temporal_observations(root,b);obs_status="VERIFIED_OBS_MONTHS_AND_BASELINE"
    histrows=[];decades=[]
    x=b[[v+"_observed" for v in AXES]].to_numpy(float)
    for name,a in accepted.items():
        for scope,g in [("own_complete",a["ok"]),("expanded_common",masks["expanded"])]:
            if not g.any():continue
            assert (a["ok"]|~g).all()
            h=a["hist"].mean(axis=0)
            for wt,w in weights(b,a["mapping"],g).items():
                for j,v in enumerate(AXES):
                    histrows.append(dict(model=name,scope=scope,weighting=wt,variable=v,n=int(g.sum()),**weighted_stats(h[g,j],x[g,j],w.copy())))
                    if obs is not None:
                        native_change=a["hist"][10:,g,j].mean(axis=0)-a["hist"][:10,g,j].mean(axis=0)
                        obs_change=obs[10:,g,j].mean(axis=0)-obs[:10,g,j].mean(axis=0)
                        st=weighted_stats(native_change,obs_change,w.copy());base=weighted_stats(np.zeros_like(obs_change),obs_change,w.copy())
                        decades.append(dict(model=name,scope=scope,weighting=wt,variable=v,n=int(g.sum()),**st,persistence_rmse=base["rmse"]))
    support={k:summary(v,b)|{"models":len(sets[k]),"institution_count":len({accepted[m]["info"]["institution"] for m in sets[k]})} for k,v in masks.items()}
    ready=len(sets["expanded"])>=10 and support["expanded"]["tile_pct"]>=80 and support["expanded"]["area_pct"]>=80 and not unresolved
    result=dict(status="ROSTER_AND_SUPPORT_READY" if ready else "ROSTER_OR_SUPPORT_HOLD",accepted=log,failed=failed,unresolved_technical=unresolved,sets=sets,support=support,observational_temporal_support=obs_status,limits="Historical climatological and decade-change comparison, not future projection skill; no future novelty outcomes opened.")
    pd.DataFrame(log).to_csv(out/"model_support.csv",index=False)
    pd.DataFrame(histrows).to_csv(out/"historical_common_diagnostics.csv",index=False)
    pd.DataFrame(decades).to_csv(out/"observed_decade_change_diagnostics.csv",index=False)
    pd.DataFrame({"tile":b.tile,**masks}).to_csv(out/"common_support.csv",index=False)
    (out/"roster.json").write_text(json.dumps(result,indent=2))
    print("ROSTER_RESULT",json.dumps(result),flush=True)
    for name,rr in [("HISTORICAL",histrows),("DECADE_CHANGE",decades)]:
        q=pd.DataFrame(rr)
        if len(q):
            cols=["bias","mae","rmse","spatial_r"]+(["persistence_rmse"] if name=="DECADE_CHANGE" else [])
            print(name+"_COMMON_TILE_RANGES",q.query("scope=='expanded_common' and weighting=='tile'").groupby("variable")[cols].agg(["min","median","max"]).round(4).to_json(),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("catalog",type=Path);p.add_argument("models",type=Path);p.add_argument("out",type=Path);a=p.parse_args();run(a.root,a.catalog,a.models,a.out)
