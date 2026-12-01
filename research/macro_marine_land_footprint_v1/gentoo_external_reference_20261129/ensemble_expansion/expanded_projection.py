"""Post-roster expanded novelty projection with fixed reference, support and agreement.
Read no outcomes until the independently written roster/support gate passes."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Proj,Transformer
from native_model_gate import frame,AXES
from freeze_roster import inspect_model,STRICT,OLD,summary
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scenario_exposure"))
from emergence import distances,event,pair,self_test,YEARS,CENSOR,EPS
from joint_novelty import nearest
from thermal_gap import source

EXPS=["ssp245","ssp585"]; Q=[.90,.95,.99]; AGR=[2/3,.8,.9,1.]
ENDS=[2060,2100]; MILE=[2050,2070,2096]
def wmodels(names,inst,kind):
    if kind=="model_equal":return np.ones(len(names))/len(names)
    groups=[inst[n] for n in names];u=set(groups)
    return np.array([1/(len(u)*groups.count(g)) for g in groups])
def score(flags,w):
    return np.tensordot(w,flags.astype(float),axes=(0,0))
def agree(frac,p):return frac>=p-EPS
def weights(b,mask,corrected):
    bl=b.block[mask];bc=bl.value_counts()
    return {"tile":np.ones(mask.sum()),"area":b.rock_area_m2[mask].to_numpy(float),"area_corrected":corrected[mask],"block_equal":1/bl.map(bc).to_numpy(float)}
def rate(a,g,w):
    if not g.any():return None
    return float(100*np.average(a[g],weights=w))
def measures(flags,g,ww):
    return {k+"_pct":rate(flags,g,w) for k,w in ww.items()}|{"n_flag":int((flags&g).sum())}
def comparison(lo,hi,fl,fh):
    return {"moderate":lo,"high":hi,"shared":lo&hi,"high_only":hi&~lo,"moderate_only":lo&~hi,"neither_agreed":~lo&~hi,"strict_0_to_all":(fl<=EPS)&(fh>=1-EPS),"strict_all_to_0":(fl>=1-EPS)&(fh<=EPS),"low_to_high_80":(fl<=.2+EPS)&(fh>=.8-EPS)}
def run(root,models,roster_path,out):
    self_test();out.mkdir(parents=True,exist_ok=True)
    r=json.loads(roster_path.read_text())
    assert r["status"]=="ROSTER_AND_SUPPORT_READY",r["status"]
    _,b=frame(root);n=len(b);blocks=b.block.to_numpy();tile=b.tile.to_numpy()
    x=b[[v+"_observed" for v in AXES]].to_numpy(float);mu=x.mean(axis=0);sd=x.std(axis=0);z=(x-mu)/sd
    assert n==1401 and np.isfinite(z).all() and (sd>0).all()
    sets=r["sets"];names=sets["expanded"];inst={q["model"]:q["institution"] for q in r["accepted"]}
    paths={};clips={};valid={};qa=[]
    old=source(root,"future","primary_tile_scenarios.csv")
    for q in r["accepted"]:
        m=q["model"];info,mp,a,hist,ok=inspect_model(models/q["folder"],b)
        idx={c:i for i,c in enumerate(zip(a["grid_y"],a["grid_x"]))}
        ix=[idx[c] for c in zip(mp.grid_y,mp.grid_x)]
        B=hist.mean(axis=0);valid[m]=ok
        for e in EXPS:
            a1=np.stack([a[v+"__"+e][:,ix] for v in AXES],axis=-1)
            rolling=np.stack([a1[i:i+20].mean(axis=0) for i in range(67)])
            raw=x[None,:,:]+rolling-B[None,:,:]
            clip=(raw[:,:,0]<0)|(raw[:,:,0]>100)
            raw[:,:,0]=np.clip(raw[:,:,0],0,100);raw[:,~ok,:]=np.nan
            paths[m,e]=(raw-mu)/sd;clips[m,e]=clip
            if m in OLD:
                for yr in ENDS:
                    g=old.query("model==@m and experiment==@e and period==@period") if False else old[(old.model==m)&(old.experiment==e)&(old.period==f"{yr-19}-{yr}")].sort_values("tile")
                    j=yr-2034;expected=g[[v+"_conditional" for v in AXES]].to_numpy(float)
                    assert np.array_equal(g.tile,tile) and np.allclose(raw[j],expected,rtol=0,atol=1e-8)
                    qa.append(float(np.max(np.abs(raw[j]-expected))))
    assert len(qa)==12
    masks={k:np.logical_and.reduce([valid[m] for m in mm]) for k,mm in sets.items()}
    assert masks["original3"].all()
    for k,g in masks.items():assert summary(g,b)["tiles"]==r["support"][k]["tiles"]
    compare_sets=[("original3_original",sets["original3"],masks["original3"]),("original3_common",sets["original3"],masks["expanded"]),("strict12_own",sets["strict12"],masks["strict12"]),("strict12_common",sets["strict12"],masks["expanded"]),("expanded_common",names,masks["expanded"])]
    x0=-3500000+(tile%700+.5)*10000;y0=3500000-(tile//700+.5)*10000
    lon,lat=Transformer.from_crs(3031,4326,always_xy=True).transform(x0,y0)
    scale=np.asarray(Proj("EPSG:3031").get_factors(lon,lat).areal_scale)
    corrected=b.rock_area_m2.to_numpy(float)/scale
    assert np.isfinite(corrected).all() and (corrected>0).all()
    cohorts={"all_coast":np.ones(n,bool),"recorded_any":b.recorded_any.to_numpy(bool)}
    for s in ["ADPE","CHPE","GEPE"]:cohorts["recorded_"+s]=b["recorded_"+s].to_numpy(bool)
    rows=[];time=[];delays=[];permodel=[];looc=[];tiles=[];curves=[]
    for mode in ["held_block","held_tile"]:
        mask=blocks[:,None]==blocks[None,:] if mode=="held_block" else np.eye(n,dtype=bool)
        h=nearest(z,z,mask)
        d={k:distances(v,z,blocks,mode) for k,v in paths.items()}
        for q in Q:
            th=np.quantile(h,q);hn=h>th+EPS
            if mode=="held_block" and q==.95:assert abs(th-.4148342151263905)<1e-10
            ev={k:event(v>th+EPS,valid[k[0]]) for k,v in d.items()}
            paird={m:pair(ev[m,"ssp245"],ev[m,"ssp585"]) for m in names}
            for tag,mm,common in compare_sets:
                allclip=np.stack([clips[m,e].any(axis=0) for m in mm for e in EXPS]).any(axis=0)
                time_scopes={"complete":common,"historical_non_novel":common&~hn,"all_window_unclipped":common&~allclip}
                periodflags={yr:np.stack([[d[m,e][yr-2034]>th+EPS for m in mm] for e in EXPS]) for yr in ENDS}
                t_on=np.stack([[ev[m,e]["onset"] for m in mm] for e in EXPS])
                t_perm=np.stack([[ev[m,e]["permanent_onset"] for m in mm] for e in EXPS])
                early=np.stack([paird[m]["high_earlier"] for m in mm]);reverse=np.stack([paird[m]["moderate_earlier"] for m in mm])
                known=np.stack([np.where(np.isfinite(paird[m]["exact_delay"]),paird[m]["exact_delay"],paird[m]["moderate_censored_delay_lower_bound"]) for m in mm])
                for kind in ["model_equal","institution_equal"]:
                    w=wmodels(mm,inst,kind)
                    for p in AGR:
                        ident=dict(roster=tag,models=len(mm),mode=mode,q=q,threshold=float(th),agreement=p,weighting=kind)
                        ef=score(early,w);rf=score(reverse,w)
                        for yr,F in periodflags.items():
                            fl,fh=score(F[0],w),score(F[1],w)
                            cats=comparison(agree(fl,p),agree(fh,p),fl,fh)
                            period_clip=np.stack([clips[m,e][yr-2034] for m in mm for e in EXPS]).any(axis=0)
                            scopes={"complete":common,"historical_non_novel":common&~hn,"paired_period_unclipped":common&~period_clip}
                            for scope,g0 in scopes.items():
                                for cohort,k in cohorts.items():
                                    g=g0&k;ww=weights(b,g,corrected)
                                    row=ident|dict(scope=scope,cohort=cohort,period=f"{yr-19}-{yr}",n=int(g.sum()),area_km2=float(b.rock_area_m2[g].sum()/1e6))
                                    for cat,f1 in cats.items():
                                        for v,val in measures(f1,g,ww).items():row[cat+"_"+v]=val
                                    for v in ww:
                                        a1=row["high_"+v+"_pct"];a0=row["moderate_"+v+"_pct"]
                                        row["net_"+v+"_pp"]=a1-a0 if a1 is not None else None
                                        if a1 is not None:assert abs(row["net_"+v+"_pp"]-(row["high_only_"+v+"_pct"]-row["moderate_only_"+v+"_pct"]))<1e-8
                                    rows.append(row)
                            if mode=="held_block" and q==.95 and p==.8 and kind=="model_equal" and tag=="expanded_common":
                                tiles.append(pd.DataFrame(dict(tile=tile,period=f"{yr-19}-{yr}",common=common,model_frac_245=fl,model_frac_585=fh,earlier_frac=ef,reverse_frac=rf,clipped_any_period=period_clip)))
                        for scope,g0 in time_scopes.items():
                            for cohort,k in cohorts.items():
                                g=g0&k;ww=weights(b,g,corrected)
                                row=ident|dict(scope=scope,cohort=cohort,n=int(g.sum()))
                                for cat,flag in [("high_earlier",agree(ef,p)),("moderate_earlier",agree(rf,p)),("delay_at_least_5",agree(score(early&(known>=5),w),p)),("delay_at_least_10",agree(score(early&(known>=10),w),p))]:
                                    for v,val in measures(flag,g,ww).items():row[cat+"_"+v]=val
                                delays.append(row)
                                for yr in MILE:
                                    for typ,ts in [("confirmed",t_on),("persistent",t_perm)]:
                                        fl=score(np.isfinite(ts[0])&(ts[0]<=yr),w);fh=score(np.isfinite(ts[1])&(ts[1]<=yr),w)
                                        a0,a1=agree(fl,p),agree(fh,p)
                                        rr=ident|dict(scope=scope,cohort=cohort,n=int(g.sum()),year=yr,onset_type=typ,moderate_n=int((a0&g).sum()),high_n=int((a1&g).sum()),net_n=int((a1&g).sum()-(a0&g).sum()))
                                        for v,ww0 in ww.items():
                                            rr["moderate_"+v+"_pct"]=rate(a0,g,ww0);rr["high_"+v+"_pct"]=rate(a1,g,ww0)
                                        time.append(rr)
                        if mode=="held_block" and q==.95 and p==.8 and kind=="model_equal" and tag=="expanded_common":
                            for scope,g0 in time_scopes.items():
                                for cohort,k in cohorts.items():
                                    g=g0&k
                                    for yr in range(2034,2097):
                                        for e,ts in zip(EXPS,t_on):
                                            f1=agree(score(np.isfinite(ts)&(ts<=yr),w),p)
                                            curves.append(dict(scope=scope,cohort=cohort,year=yr,experiment=e,n=int(g.sum()),n_onset=int((f1&g).sum())))
                # Primary per-model distributions and leave-model/institution-out on same support.
                if mode=="held_block" and q==.95:
                    g=common;ww=weights(b,g,corrected)
                    for i,m in enumerate(mm):
                        for yr,F in periodflags.items():
                            for e,flag in zip(EXPS,F[:,i]):
                                permodel.append(dict(roster=tag,model=m,experiment=e,period=f"{yr-19}-{yr}",n=int(g.sum()),**measures(flag,g,ww)))
                    if tag=="expanded_common":
                        F=periodflags[2100]
                        for typ in ["model","institution"]:
                            groups=mm if typ=="model" else sorted(set(inst[m] for m in mm))
                            for omit in groups:
                                keep=np.array([m!=omit if typ=="model" else inst[m]!=omit for m in mm])
                                sub=[m for m,ok in zip(mm,keep) if ok];w=wmodels(sub,inst,"model_equal" if typ=="model" else "institution_equal")
                                fl,fh=score(F[0,keep],w),score(F[1,keep],w)
                                a0,a1=agree(fl,.8),agree(fh,.8)
                                yl=agree(score(np.isfinite(t_on[0,keep])&(t_on[0,keep]<=2096),w),.8);yh=agree(score(np.isfinite(t_on[1,keep])&(t_on[1,keep]<=2096),w),.8)
                                looc.append(dict(omit_type=typ,omitted=omit,models=len(sub),net_area_pp=rate(a1,g,ww["area"])-rate(a0,g,ww["area"]),net_onset_n=int((yh&g).sum()-(yl&g).sum())))
    tabs={"paired_period_summary":pd.DataFrame(rows),"onset_summary":pd.DataFrame(time),"paired_delay_summary":pd.DataFrame(delays),"per_model_period":pd.DataFrame(permodel),"leave_group_out":pd.DataFrame(looc),"primary_tile_periods":pd.concat(tiles,ignore_index=True),"primary_curves":pd.DataFrame(curves)}
    for name,tab in tabs.items():tab.to_csv(out/(name+".csv"),index=False)
    P=tabs["paired_period_summary"];T=tabs["onset_summary"];D=tabs["paired_delay_summary"]
    primary="mode=='held_block' and q==.95 and agreement==.8 and weighting=='model_equal' and scope=='complete'"
    oldp=P.query(primary+" and roster=='original3_original' and cohort=='all_coast'").sort_values("period")
    assert np.allclose(oldp.moderate_area_pct,[22.117,28.990],atol=.001) and np.allclose(oldp.high_area_pct,[22.348,50.245],atol=.001)
    oldd=D.query(primary+" and roster=='original3_original' and cohort=='all_coast'")
    assert oldd.high_earlier_n_flag.iloc[0]==224
    oldt=T.query(primary+" and roster=='original3_original' and cohort=='all_coast' and onset_type=='confirmed'").sort_values("year")
    assert oldt.moderate_n.tolist()==[232,449,593] and oldt.high_n.tolist()==[290,542,778]
    print("ORIGINAL_THREE_REPLAY_PASS",max(qa),flush=True)
    print("PRIMARY_PERIOD\n"+P.query(primary)[["roster","period","cohort","n","moderate_area_pct","high_area_pct","net_area_pp","moderate_n_flag","high_n_flag","strict_0_to_all_n_flag"]].round(3).to_string(index=False),flush=True)
    print("PRIMARY_ONSET\n"+T.query(primary+" and onset_type=='confirmed'")[["roster","cohort","n","year","moderate_n","high_n","net_n"]].to_string(index=False),flush=True)
    print("PRIMARY_DELAY\n"+D.query(primary)[["roster","cohort","n","high_earlier_n_flag","moderate_earlier_n_flag","delay_at_least_5_n_flag","delay_at_least_10_n_flag"]].to_string(index=False),flush=True)
    print("LATE_SENSITIVITY\n"+P.query("roster=='expanded_common' and period=='2081-2100'").groupby(["scope","cohort"])["net_area_pp"].agg(["min","max"]).round(3).to_string(),flush=True)
    print("ONSET_SENSITIVITY\n"+T.query("roster=='expanded_common' and year==2096 and onset_type=='confirmed'").groupby(["scope","cohort"])["net_n"].agg(["min","max"]).to_string(),flush=True)
    print("LOO_RANGES",tabs["leave_group_out"].groupby("omit_type")[["net_area_pp","net_onset_n"]].agg(["min","max"]).round(3).to_json(),flush=True)
    (out/"receipt.json").write_text(json.dumps(dict(status="EXPANDED_PROJECTION_COMPLETE",models=len(names),original_replay_max_error=max(qa),support=r["support"],thresholds=Q,agreement=AGR,limits="Conditional fixed-frame physical novelty; no biological forecast, no probability, no multi-member effect yet."),indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("models",type=Path);p.add_argument("roster",type=Path);p.add_argument("out",type=Path);a=p.parse_args();run(a.root,a.models,a.roster,a.out)
