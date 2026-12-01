"""Nested member sensitivity, equal total weight per model, same common support.
The primary 27-model results remain unchanged."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from native_model_gate import frame,AXES,EXPS,YEARS as NATIVE_YEARS
from freeze_roster import inspect_model,summary
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"scenario_exposure"))
from emergence import distances,event,pair,self_test,YEARS,EPS
from joint_novelty import nearest
from expanded_projection import agree,score,wmodels

def run(root,roster,catalog,metadata_fail,models,extras,out):
    self_test();out.mkdir(parents=True,exist_ok=True)
    _,b=frame(root);tile=b.tile.to_numpy();blocks=b.block.to_numpy();area=b.rock_area_m2.to_numpy(float)
    r=json.loads((roster/"roster.json").read_text());assert r["status"]=="ROSTER_AND_SUPPORT_READY" and len(r["accepted"])==27
    q=json.loads(catalog.read_text());assert len(q["chosen"])==31 and len(q["accepted"])==22 and len(q["failed"])==9 and not q["missing"]
    md=json.loads(metadata_fail.read_text())
    for fail in q["failed"]:
        a=[z for z in md if z["key"]==fail["key"]]
        assert len(a)==len(fail["failed_metadata"]) and all((z["parent_variant_label"] not in [None,"",z["expected_member"]]) or z["shape"][0]<(240 if z["experiment"]=="historical" else 1032) for z in a),(fail["key"],a)
    x=b[[v+"_observed" for v in AXES]].to_numpy(float);mu=x.mean(0);sd=x.std(0);z=(x-mu)/sd
    inputs={};mapped={};inst={};primary=[];all_keys=[];initial_keys=[];failed=[];logs=[]
    for a in r["accepted"]:
        m=a["model"];info,mp,ann,hist,ok=inspect_model(models/a["folder"],b);key=m+"__"+a["member"]
        inst[m]=a["institution"];primary.append(key);all_keys.append(key);initial_keys.append(key)
        inputs[key]=(m,ann,mp,ok);mapped[m]=(mp,ann)
    for a in q["accepted"]:
        key=a["key"];m=a["model"];folder=extras/("extra-native-"+key)
        if not (folder/"receipt.json").exists():
            f=json.loads((folder/"failure.json").read_text());failed.append(f);continue
        info=json.loads((folder/"receipt.json").read_text());assert info["key"]==key and info["status"]=="COMPLETE_MEMBER_EXTRACTION"
        with np.load(folder/"annual_native.npz") as f:ann={k:f[k] for k in f.files}
        mp,pann=mapped[m]
        for c in ["grid_y","grid_x"]:assert np.array_equal(ann[c],pann[c])
        lookup={c:i for i,c in enumerate(zip(ann["grid_y"],ann["grid_x"]))};ix=[lookup[c] for c in zip(mp.grid_y,mp.grid_x)]
        ok=mp.distance_km.to_numpy()<=100
        for e in EXPS:
            assert np.array_equal(ann[e+"_years"],list(NATIVE_YEARS[e]))
            for v in AXES:
                a0=ann[v+"__"+e];assert a0.shape==(len(NATIVE_YEARS[e]),len(lookup))
                ok &= np.isfinite(a0[:,ix]).all(0)
        assert int(ok.sum())==info["complete_tiles"]
        inputs[key]=(m,ann,mp,ok);all_keys.append(key)
        if a["initial_condition_only"]:initial_keys.append(key)
        logs.append(info)
    assert len(logs)+len(failed)==22
    unresolved=[f for f in failed if f["status"]!="GEOMETRY_HOLD"]
    assert not unresolved,unresolved
    assert len(all_keys)>27
    common=np.logical_and.reduce([inputs[k][3] for k in all_keys])
    primary_common=np.logical_and.reduce([inputs[k][3] for k in primary])
    sm=summary(common,b);assert primary_common.sum()==1362
    assert sm["tile_pct"]>=80 and sm["area_pct"]>=80,sm
    print("MEMBER_COMMON_SUPPORT",json.dumps(sm|dict(extra_success=len(logs),extra_models=len({a["model"] for a in logs}),total_members=len(all_keys),initial_condition_only_extras=len(initial_keys)-27,failed=failed)),flush=True)
    paths={};clip={};valid={}
    for k,(m,ann,mp,ok) in inputs.items():
        lookup={c:i for i,c in enumerate(zip(ann["grid_y"],ann["grid_x"]))};ix=[lookup[c] for c in zip(mp.grid_y,mp.grid_x)]
        h=np.stack([ann[v+"__historical"][:,ix] for v in AXES],axis=-1).mean(0)
        valid[k]=ok
        for e in ["ssp245","ssp585"]:
            a=np.stack([ann[v+"__"+e][:,ix] for v in AXES],axis=-1)
            rolling=np.stack([a[i:i+20].mean(0) for i in range(67)])
            raw=x[None]+rolling-h[None]
            clip[k,e]=(raw[:,:,0]<0)|(raw[:,:,0]>100)
            raw[:,:,0]=np.clip(raw[:,:,0],0,100);raw[:,~ok,:]=np.nan
            paths[k,e]=(raw-mu)/sd
    def weighted(keys,kind):
        names=sorted({inputs[k][0] for k in keys});assert len(names)==27
        mw=dict(zip(names,wmodels(names,inst,kind)));count={m:sum(inputs[k][0]==m for k in keys) for m in names}
        w=np.array([mw[inputs[k][0]]/count[inputs[k][0]] for k in keys])
        assert abs(w.sum()-1)<1e-12 and all(abs(w[[inputs[k][0]==m for k in keys]].sum()-mw[m])<1e-12 for m in names)
        return w
    cohorts={"all_coast":np.ones(len(b),bool),"recorded_any":b.recorded_any.to_numpy(bool)}
    for s in ["ADPE","CHPE","GEPE"]:cohorts["recorded_"+s]=b["recorded_"+s].to_numpy(bool)
    variants={"primary27_matched":primary,"nested_all":all_keys,"nested_initial_only":initial_keys}
    allclip=np.logical_or.reduce([clip[k,e].any(0) for k in all_keys for e in ["ssp245","ssp585"]])
    period_clip={yr:np.logical_or.reduce([clip[k,e][yr-2034] for k in all_keys for e in ["ssp245","ssp585"]]) for yr in [2060,2100]}
    rows=[];time=[];delay=[]
    def stat(a,g):
        return (int((a&g).sum()),float(100*np.average(a[g],weights=area[g])) if g.any() else np.nan)
    for mode in ["held_block","held_tile"]:
        mask=blocks[:,None]==blocks[None,:] if mode=="held_block" else np.eye(len(b),dtype=bool)
        h=nearest(z,z,mask);dist={k:distances(v,z,blocks,mode) for k,v in paths.items()}
        for q in [.90,.95,.99]:
            th=np.quantile(h,q);hn=h>th+EPS
            if mode=="held_block" and q==.95:assert abs(th-.4148342151263905)<1e-10
            ev={k:event(v>th+EPS,valid[k[0]]) for k,v in dist.items()}
            paired={k:pair(ev[k,"ssp245"],ev[k,"ssp585"]) for k in all_keys}
            for tag,keys in variants.items():
                on=np.stack([[ev[k,e]["onset"] for k in keys] for e in ["ssp245","ssp585"]])
                perm=np.stack([[ev[k,e]["permanent_onset"] for k in keys] for e in ["ssp245","ssp585"]])
                earlier=np.stack([paired[k]["high_earlier"] for k in keys]);rev=np.stack([paired[k]["moderate_earlier"] for k in keys])
                bound=np.stack([np.where(np.isfinite(paired[k]["exact_delay"]),paired[k]["exact_delay"],paired[k]["moderate_censored_delay_lower_bound"]) for k in keys])
                for kind in ["model_equal","institution_equal"]:
                    w=weighted(keys,kind)
                    ef,rf=score(earlier,w),score(rev,w)
                    dd={j:score(earlier&(bound>=j),w) for j in [5,10]}
                    for p in [2/3,.8,.9,1.]:
                        ident=dict(variant=tag,models=27,members=len(keys),mode=mode,q=q,agreement=p,weighting=kind)
                        for yr in [2060,2100]:
                            fl,fh=[score(np.stack([dist[k,e][yr-2034]>th+EPS for k in keys]),w) for e in ["ssp245","ssp585"]]
                            lo,hi=agree(fl,p),agree(fh,p)
                            for scope,g0 in [("complete",common),("historical_non_novel",common&~hn),("paired_period_unclipped",common&~period_clip[yr])]:
                                for cohort,k in cohorts.items():
                                    g=g0&k;n0,a0=stat(lo,g);n1,a1=stat(hi,g)
                                    rows.append(ident|dict(scope=scope,cohort=cohort,n=int(g.sum()),period=f"{yr-19}-{yr}",moderate_n=n0,high_n=n1,moderate_area_pct=a0,high_area_pct=a1,net_area_pp=a1-a0))
                        for scope,g0 in [("complete",common),("historical_non_novel",common&~hn),("all_window_unclipped",common&~allclip)]:
                            for cohort,k in cohorts.items():
                                g=g0&k
                                delay.append(ident|dict(scope=scope,cohort=cohort,n=int(g.sum()),earlier_n=int((agree(ef,p)&g).sum()),reverse_n=int((agree(rf,p)&g).sum()),delay5_n=int((agree(dd[5],p)&g).sum()),delay10_n=int((agree(dd[10],p)&g).sum())))
                                for yy in [2050,2070,2096]:
                                    for typ,a in [("confirmed",on),("persistent",perm)]:
                                        lo,hi=[agree(score(np.isfinite(a[i])&(a[i]<=yy),w),p) for i in range(2)]
                                        n0,a0=stat(lo,g);n1,a1=stat(hi,g)
                                        time.append(ident|dict(scope=scope,cohort=cohort,n=int(g.sum()),year=yy,onset_type=typ,moderate_n=n0,high_n=n1,net_n=n1-n0,moderate_area_pct=a0,high_area_pct=a1))
    P,T,D=map(pd.DataFrame,[rows,time,delay])
    P.to_csv(out/"member_period_summary.csv",index=False);T.to_csv(out/"member_onset_summary.csv",index=False);D.to_csv(out/"member_delay_summary.csv",index=False)
    pd.DataFrame({"tile":tile,"primary_common":primary_common,"nested_common":common,"nested_unclipped":common&~allclip}).to_csv(out/"member_common_support.csv",index=False)
    (out/"member_receipt.json").write_text(json.dumps(dict(status="MEMBER_SENSITIVITY_COMPLETE",support=sm,total_members=len(all_keys),extra_success=logs,extra_failed=failed,metadata_excluded=json.loads(catalog.read_text())["failed"],initial_only_total=len(initial_keys),initial_only_note="same i,p,f; r differs",limits="partial availability-selected nested sensitivity; not balanced or independent ensemble"),indent=2))
    filt="mode=='held_block' and q==.95 and agreement==.8 and weighting=='model_equal'"
    print("MEMBER_PRIMARY_PERIOD\n"+P.query(filt+" and period=='2081-2100' and cohort in ['all_coast','recorded_any']")[["variant","members","scope","cohort","n","moderate_area_pct","high_area_pct","net_area_pp"]].round(3).to_string(index=False),flush=True)
    print("MEMBER_PRIMARY_ONSET\n"+T.query(filt+" and year==2096 and onset_type=='confirmed' and cohort in ['all_coast','recorded_any']")[["variant","scope","cohort","n","moderate_n","high_n","net_n"]].to_string(index=False),flush=True)
    print("MEMBER_PRIMARY_DELAY\n"+D.query(filt+" and cohort in ['all_coast','recorded_any']")[["variant","scope","cohort","n","earlier_n","delay5_n","delay10_n"]].to_string(index=False),flush=True)
    print("MEMBER_SENSITIVITY_RANGE",P.query("period=='2081-2100' and cohort=='all_coast'").groupby(["variant","scope"]).net_area_pp.agg(["min","max"]).round(3).to_json(),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for s in ["root","roster","catalog","metadata_fail","models","extras","out"]:p.add_argument(s,type=Path)
    a=p.parse_args();run(a.root,a.roster,a.catalog,a.metadata_fail,a.models,a.extras,a.out)
