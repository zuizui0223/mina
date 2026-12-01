"""20-year climate novelty emergence, with six-path common support and explicit censoring."""
import argparse, hashlib, itertools, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"diagnostics"))
from thermal_gap import source, AXES
from joint_novelty import KEYS, OBS, FUT, nearest
from paired_scenario import MODELS, EXPS, PERIODS, LABELS

YEARS=np.arange(2034,2101)
CENSOR=2096
EPS=1e-12

def event(flag, support):
    """First 5-year run onset, confirmed by onset+4; not necessarily permanent."""
    flag=np.asarray(flag,bool);support=np.asarray(support,bool)
    assert flag.shape==(len(YEARS),len(support))
    runs=np.lib.stride_tricks.sliding_window_view(flag,5,axis=0).all(axis=-1)
    seen=runs.any(axis=0)&support
    onset=np.where(seen,YEARS[runs.argmax(axis=0)],np.nan)
    state=np.where(~support,"unsupported",np.where(seen,"event","right_censored"))
    # Consecutive novel years from last window backwards.
    final_run=np.cumprod(flag[::-1],axis=0).sum(axis=0)
    permanent=np.where(support&(final_run>=5),2101-final_run,np.nan)
    late=(support&~seen&(final_run>0)&(final_run<5))
    reverted=support&seen&((~flag)&(YEARS[:,None]>onset[None,:])).any(axis=0)
    return dict(onset=onset,confirmation=onset+4,status=state,
                ever_crossed=support&flag.any(axis=0),late_unconfirmed=late,
                transient_only=support&~seen&flag.any(axis=0)&~late,
                reverted_after_event=reverted,permanent_onset=permanent)

def self_test():
    a=np.zeros((67,7),bool)
    a[0:5,0]=1;a[6:10,1]=1;a[-4:,2]=1;a[-5:,3]=1;a[:,4]=1;a[:7,5]=1
    support=np.array([1,1,1,1,1,0,1],bool)
    t=event(a,support)
    assert np.allclose(t["onset"],[2034,np.nan,np.nan,2096,2034,np.nan,np.nan],equal_nan=True)
    assert t["status"].tolist()==["event","right_censored","right_censored","event","event","unsupported","right_censored"]
    assert t["late_unconfirmed"].sum()==1 and t["transient_only"].sum()==1
    assert t["reverted_after_event"].sum()==1
    assert np.allclose(t["permanent_onset"],[np.nan,np.nan,np.nan,2096,2034,np.nan,np.nan],equal_nan=True)

def distances(y,z,blocks,mode):
    # y: time x tile x axis; support excludes an entire tile path when incomplete.
    out=np.full(y.shape[:2],np.nan)
    valid=np.isfinite(y).all(axis=(0,2))
    if mode=="held_block":
        for b in np.unique(blocks):
            idx=np.flatnonzero((blocks==b)&valid)
            if not len(idx):continue
            tree=cKDTree(z[blocks!=b]);v=y[:,idx,:]
            out[:,idx]=tree.query(v.reshape(-1,3),k=1)[0].reshape(v.shape[:2])
    else:
        idx=np.flatnonzero(valid)
        if len(idx):
            tree=cKDTree(z);v=y[:,idx,:]
            d,j=tree.query(v.reshape(-1,3),k=2)
            own=np.tile(idx,len(y))
            out[:,idx]=np.where(j[:,0]==own,d[:,1],d[:,0]).reshape(v.shape[:2])
    return out

def pair(lo,hi):
    s=(lo["status"]!="unsupported")&(hi["status"]!="unsupported")
    a=lo["onset"];b=hi["onset"];both=s&np.isfinite(a)&np.isfinite(b)
    earlier_hi=s&np.isfinite(b)&(~np.isfinite(a)|(a>b))
    earlier_lo=s&np.isfinite(a)&(~np.isfinite(b)|(a<b))
    tied=both&(a==b)
    unresolved=s&~(earlier_hi|earlier_lo|tied)
    exact=np.where(both,a-b,np.nan)
    # If high-emission onset observed but moderate censored, first possible
    # unobserved onset is 2097; this is a bound, not an imputed year.
    lower=np.where(earlier_hi&~np.isfinite(a),CENSOR+1-b,np.nan)
    assert np.array_equal(unresolved,s&~np.isfinite(a)&~np.isfinite(b))
    return dict(supported=s,both_events=both,high_earlier=earlier_hi,moderate_earlier=earlier_lo,tied=tied,
                both_censored=unresolved,exact_delay=exact,moderate_censored_delay_lower_bound=lower)

def run(root,annual_root,out):
    self_test();out.mkdir(parents=True,exist_ok=True)
    panel=source(root,"future","primary_tile_scenarios.csv")
    frame=source(root,"frame","opportunity_tiles.csv").query("band_km==5")
    groups={k:g.sort_values("tile").reset_index(drop=True) for k,g in panel.groupby(KEYS)}
    assert set(groups)==set(itertools.product(MODELS,EXPS,PERIODS))
    base=groups[(MODELS[0],EXPS[0],PERIODS[0])].merge(frame[["tile","block"]+LABELS],on=["tile","block"],validate="one_to_one").sort_values("tile").reset_index(drop=True)
    assert len(base)==1401 and base.block.nunique()==56 and not base.tile.duplicated().any()
    assert base[LABELS].isin([0,1]).all().all() and base[LABELS].sum().tolist()==[31,62,37]
    base["recorded_any"]=base[LABELS].any(axis=1)
    assert base.recorded_any.sum()==108
    tile=base.tile.to_numpy();blocks=base.block.to_numpy()
    x=base[OBS].to_numpy(float);mu=x.mean(axis=0);sd=x.std(axis=0);z=(x-mu)/sd
    assert np.isfinite(z).all() and (sd>0).all()
    for k,g in groups.items():
        assert np.array_equal(g.tile,tile) and np.array_equal(g.block,blocks)
        assert np.allclose(g[OBS+["rock_area_m2"]],base[OBS+["rock_area_m2"]],atol=1e-10,rtol=0)
    paths={};clip={};complete={};qa=[]
    for m in MODELS:
        folder=annual_root/("annual-native-"+m)
        receipt=json.loads((folder/"receipt.json").read_text())
        assert receipt["status"]=="ALL_NINE_SOURCE_REPLAYED" and receipt["model"]==m and len(receipt["stores"])==9
        mapping=pd.read_csv(folder/"mapping.csv").sort_values("tile").reset_index(drop=True)
        assert np.array_equal(mapping.tile,tile) and np.array_equal(mapping.block,blocks) and (mapping.distance_km<=100).all()
        with np.load(folder/"annual_native.npz") as a:
            cells=list(zip(a["grid_y"],a["grid_x"]));assert len(set(cells))==len(cells)
            lookup={p:i for i,p in enumerate(cells)}
            ix=[lookup[p] for p in zip(mapping.grid_y,mapping.grid_x)]
            assert np.array_equal(a["historical_years"],np.arange(1995,2015))
            hist=np.stack([a[v+"__historical"][:,ix] for v in AXES],axis=-1)
            B=hist.mean(axis=0)
            for e in EXPS:
                assert np.array_equal(a[e+"_years"],np.arange(2015,2101))
                annual=np.stack([a[v+"__"+e][:,ix] for v in AXES],axis=-1)
                assert annual.shape==(86,1401,3)
                # Exact reconciliation of the pre-existing 20-year climatology endpoints,
                # BEFORE calculating any emergence endpoint.
                for period in PERIODS:
                    start,end=map(int,period.split("-"))
                    native=annual[start-2015:end-2015+1].mean(axis=0)-B
                    y=x+native;y[:,0]=np.clip(y[:,0],0,100)
                    g=groups[m,e,period]
                    delta_cols=[v+"_native_delta" for v in AXES]
                    d0=g[delta_cols].to_numpy(float);f0=g[FUT].to_numpy(float)
                    assert np.isfinite(native).all() and np.isfinite(y).all()
                    assert np.allclose(native,d0,rtol=0,atol=1e-8),("Native anomaly mismatch",m,e,period)
                    assert np.allclose(y,f0,rtol=0,atol=1e-8),("Conditional period mismatch",m,e,period)
                    qa.append(dict(model=m,experiment=e,period=period,tiles=len(g),max_native_delta_error=float(np.abs(native-d0).max()),max_conditional_error=float(np.abs(y-f0).max())))
                valid=np.isfinite(annual).all(axis=(0,2))&np.isfinite(B).all(axis=1)
                rolling=np.stack([annual[i:i+20].mean(axis=0) for i in range(67)])
                raw=x[None,:,:]+rolling-B[None,:,:]
                clip[m,e]=(raw[:,:,0]<0)|(raw[:,:,0]>100)
                raw[:,:,0]=np.clip(raw[:,:,0],0,100)
                raw[:,~valid,:]=np.nan
                paths[m,e]=(raw-mu)/sd;complete[m,e]=valid
    assert len(qa)==12
    pd.DataFrame(qa).to_csv(out/"period_reconciliation.csv",index=False)
    print("PERIOD_RECONCILIATION_PASS",max(q["max_conditional_error"] for q in qa),flush=True)
    common=np.stack(list(complete.values())).all(axis=0)
    unclipped=common&~np.stack([c.any(axis=0) for c in clip.values()]).any(axis=0)
    pd.DataFrame([dict(model=m,experiment=e,complete_tiles=int(v.sum()),complete_recorded=int((v&base.recorded_any).sum()),clipped_any=int((v&clip[m,e].any(axis=0)).sum())) for (m,e),v in complete.items()]).to_csv(out/"annual_support.csv",index=False)
    print("COMMON_SUPPORT",int(common.sum()),int((common&base.recorded_any).sum()),"UNCLIPPED",int(unclipped.sum()),flush=True)
    cohorts={"all_coast":np.ones(len(base),bool),"recorded_any":base.recorded_any.to_numpy()}
    cohorts.update({s:base[s].to_numpy(bool) for s in LABELS})
    area=base.rock_area_m2.to_numpy(float)
    rows=[];pairs=[];ensemble=[];details=[]
    distance_archive={"tile":tile,"years":YEARS}
    def rate(flag,mask):
        return 100*float(flag[mask].mean()) if mask.any() else np.nan
    def area_rate(flag,mask):
        return 100*float(np.average(flag[mask],weights=area[mask])) if mask.any() else np.nan
    for mode in ["held_block","held_tile"]:
        mask=blocks[:,None]==blocks[None,:] if mode=="held_block" else np.eye(len(x),dtype=bool)
        h=nearest(z,z,mask)
        dist={k:distances(v,z,blocks,mode) for k,v in paths.items()}
        for k,v in dist.items():
            distance_archive[mode+"__"+k[0]+"__"+k[1]]=v
            for end in (2060,2100):
                j=np.where(YEARS==end)[0][0]
                g=groups[k[0],k[1],f"{end-19}-{end}"]
                d=nearest((g[FUT].to_numpy(float)-mu)/sd,z,mask)
                assert np.allclose(v[j,complete[k]],d[complete[k]],atol=1e-8,rtol=0)
        for q in [.90,.95,.99]:
            th=np.quantile(h,q);hn=h>th+EPS
            if mode=="held_block" and q==.95:assert abs(th-.414834)<.000002
            ev={k:event(v>th+EPS,complete[k]) for k,v in dist.items()}
            pp={m:pair(ev[m,"ssp245"],ev[m,"ssp585"]) for m in MODELS}
            for (m,e),t in ev.items():
                d=base[["tile","block","rock_area_m2","recorded_any"]+LABELS].copy()
                d=d.assign(mode=mode,q=q,model=m,experiment=e,historical_novel=hn,common_complete=common,common_unclipped=unclipped,clipped_any=clip[m,e].any(axis=0),**t)
                details.append(d)
            for scope,select in [("all_complete",common),("historical_non_novel",common&~hn),("common_unclipped",unclipped),("historical_non_novel_unclipped",unclipped&~hn)]:
                for cohort,keep in cohorts.items():
                    g=keep&select
                    ident=dict(mode=mode,q=q,threshold=th,scope=scope,cohort=cohort,total_cohort=int(keep.sum()),n=int(g.sum()),blocks=len(set(blocks[g])),area_km2=float(area[g].sum()/1e6))
                    for (m,e),t in ev.items():
                        row=ident|dict(model=m,experiment=e,events=int((g&np.isfinite(t["onset"])).sum()),censored=int((g&(t["status"]=="right_censored")).sum()),late_unconfirmed=int((g&t["late_unconfirmed"]).sum()),transient_only=int((g&t["transient_only"]).sum()),reverted=int((g&t["reverted_after_event"]).sum()))
                        for yr in [2050,2070,2096]:
                            flag=np.isfinite(t["onset"])&(t["onset"]<=yr)
                            row|={f"by_{yr}_n":int((g&flag).sum()),f"by_{yr}_pct":rate(flag,g),f"by_{yr}_area_pct":area_rate(flag,g)}
                        rows.append(row)
                    for m,t in pp.items():
                        row=ident|dict(model=m)
                        for name in ["both_events","high_earlier","moderate_earlier","tied","both_censored"]:
                            row[name+"_n"]=int((g&t[name]).sum());row[name+"_pct"]=rate(t[name],g)
                        both=g&t["both_events"]
                        lower=g&np.isfinite(t["moderate_censored_delay_lower_bound"])
                        row["median_exact_delay_both_events"]=float(np.median(t["exact_delay"][both])) if both.any() else np.nan
                        row["moderate_censored_delay_bound_n"]=int(lower.sum())
                        row["median_delay_lower_bound_censored_subset"]=float(np.median(t["moderate_censored_delay_lower_bound"][lower])) if lower.any() else np.nan
                        pairs.append(row)
                    for e in EXPS:
                        on=np.stack([ev[m,e]["onset"] for m in MODELS])
                        perm=np.stack([ev[m,e]["permanent_onset"] for m in MODELS])
                        row=ident|dict(experiment=e)
                        for yr in [2050,2070,2096]:
                            for kind,arr in [("confirmed",on),("permanent",perm)]:
                                f=np.isfinite(arr)&(arr<=yr)
                                for k,flag in [("all",f.all(axis=0)),("any",f.any(axis=0))]:
                                    row[f"{kind}_{k}_{yr}_n"]=int((g&flag).sum())
                                    row[f"{kind}_{k}_{yr}_pct"]=rate(flag,g)
                                    row[f"{kind}_{k}_{yr}_area_pct"]=area_rate(flag,g)
                        ensemble.append(row)
                    earlier=np.stack([pp[m]["high_earlier"] for m in MODELS])
                    reverse=np.stack([pp[m]["moderate_earlier"] for m in MODELS])
                    row=ident|dict(model="all_three_direction")
                    for label,flag in [("high_earlier_all",earlier.all(axis=0)),("moderate_earlier_all",reverse.all(axis=0)),("high_earlier_any",earlier.any(axis=0)),("moderate_earlier_any",reverse.any(axis=0)),("mixed_direction",earlier.any(axis=0)&reverse.any(axis=0))]:
                        row[label+"_n"]=int((g&flag).sum());row[label+"_pct"]=rate(flag,g)
                    pairs.append(row)
    d=pd.DataFrame(rows);p=pd.DataFrame(pairs);ens=pd.DataFrame(ensemble)
    for name,table in [("model_summary",d),("paired_delay_summary",p),("ensemble_summary",ens),("tile_events",pd.concat(details,ignore_index=True))]:
        table.to_csv(out/(name+".csv"),index=False)
    np.savez_compressed(out/"distance_paths.npz",**distance_archive)
    primary="mode=='held_block' and q==.95 and scope in ['all_complete','historical_non_novel']"
    print("ENSEMBLE_PRIMARY\n"+ens.query(primary)[["scope","cohort","n","experiment","confirmed_all_2050_n","confirmed_all_2070_n","confirmed_all_2096_n","permanent_all_2096_n"]].to_string(index=False))
    print("PAIRED_PRIMARY\n"+p.query(primary)[["scope","cohort","n","model","high_earlier_n","moderate_earlier_n","both_events_n","median_exact_delay_both_events","moderate_censored_delay_bound_n","high_earlier_all_n","moderate_earlier_all_n"]].round(2).to_string(index=False))
    print("EMERGENCE_COMPLETE")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("annual_root",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    run(a.root,a.annual_root,a.out)
