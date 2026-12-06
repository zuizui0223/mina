"""Stage 11: frozen validation arithmetic tested ONLY on artificial inputs.

No real-data loader or eligibility approval is provided. Do not use the
synthetic receipt as a biological result or as authorization to fit outcomes.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import math
import sys
from pathlib import Path
import numpy as np

FEATURES = {
    "M0": ("year_centered",),
    "M1": ("year_centered", "sic_prev", "sic_change"),
    "M2": ("year_centered", "sic_prev", "sic_change",
           "sst_prev", "sst_change", "sss_prev", "sss_change"),
    "M3": ("year_centered", "sic_prev", "sic_change",
           "sst_prev", "sst_change", "sss_prev", "sss_change",
           "compound_prev", "compound_change"),
}
LAMBDA = .1
class Hold(ValueError):
    pass

def gate(meta, group="region250"):
    if group not in ("region250","region600"):
        raise Hold("unknown group")
    if not meta:
        raise Hold("empty metadata")
    seen=set(); sites={}; crosswalk={}; sectors={}
    groupyears=defaultdict(set)
    for r in meta:
        for k in ("site","method","region250","region600","sector"):
            if not isinstance(r.get(k),str) or not r[k].strip():
                raise Hold("missing metadata: "+k)
        y,p=r.get("year"),r.get("previous_year")
        if type(y) is not int or type(p) is not int or not (2005<=p<y<=2018 and y==p+1):
            raise Hold("not a consecutive in-window contrast")
        key=(r["site"],y)
        if key in seen: raise Hold("duplicate site-year")
        seen.add(key)
        v=(r["method"],r["region250"],r["region600"],r["sector"])
        if sites.setdefault(r["site"],v)!=v: raise Hold("site method/geography drift")
        if crosswalk.setdefault(r["region250"],r["region600"])!=r["region600"]:
            raise Hold("split 250km group")
        if sectors.setdefault(r["region250"],r["sector"])!=r["sector"]:
            raise Hold("ambiguous sector")
        groupyears[r[group]].add(y)
    counts={k:len(v) for k,v in sorted(groupyears.items())}
    if len(counts)<5: raise Hold("fewer than five groups")
    if min(counts.values())<6: raise Hold("fewer than six contrasts in a group")
    if sum(counts.values())<30: raise Hold("fewer than thirty group-year pairs")
    if len(set(sectors.values()))<3: raise Hold("fewer than three sectors")
    return dict(groups=len(counts),group_year_pairs=sum(counts.values()),
                group_years=counts,sectors=len(set(sectors.values())),rows=len(meta))

def weights(meta, group):
    """One group vote; within group, one site vote; within site, equal years."""
    sites=defaultdict(set); n=Counter()
    for r in meta:
        g,s=r[group],r["site"]
        sites[g].add(s); n[(g,s)]+=1
    return np.array([1/(len(sites)*len(sites[r[group]])*n[(r[group],r["site"])])
                     for r in meta],dtype=float)

def fit(X,y,w):
    X=np.asarray(X,float); y=np.asarray(y,float); w=np.asarray(w,float)
    if X.ndim!=2 or y.shape!=(len(X),) or w.shape!=y.shape or not len(X):
        raise Hold("invalid training arrays")
    if not (np.isfinite(X).all() and np.isfinite(y).all() and np.isfinite(w).all()
            and (w>0).all() and np.isclose(w.sum(),1)):
        raise Hold("nonfinite data or invalid weights")
    mu=w@X; centered=X-mu
    sd=np.sqrt(w@(centered**2))
    active=sd>1e-12
    Z=np.zeros_like(X); Z[:,active]=centered[:,active]/sd[active]
    intercept=float(w@y)
    beta=np.linalg.solve((Z.T*w)@Z+LAMBDA*np.eye(X.shape[1]), Z.T@(w*(y-intercept)))
    return dict(mean=mu,scale=sd,active=active,intercept=intercept,beta=beta)

def predict(model,X):
    X=np.asarray(X,float)
    if not np.isfinite(X).all(): raise Hold("nonfinite test predictor")
    Z=np.zeros_like(X); a=model["active"]
    Z[:,a]=(X[:,a]-model["mean"][a])/model["scale"][a]
    return model["intercept"]+Z@model["beta"]

def design(meta,features,names):
    cols=[]
    for n in names:
        if n=="year_centered":
            cols.append(np.array([r["year"]-2011.5 for r in meta],float))
        else:
            x=np.asarray(features[n],float)
            if x.shape!=(len(meta),) or not np.isfinite(x).all():
                raise Hold("incomplete/nonfinite feature: "+n)
            cols.append(x)
    return np.column_stack(cols)

def loss(meta,y,pred,group):
    return float(weights(meta,group)@np.abs(y-pred))

def subset(meta,ix):
    return [meta[i] for i in ix]

def comparison(a,b,p=None):
    # All arrays contain one MAE per held-out group on the exact same rows.
    a=np.array(a);b=np.array(b)
    x,z=float(a.mean()),float(b.mean())
    reduction=None if z<=0 else (z-x)/z
    n=len(a); improve=int(np.sum(a<b))
    persist=None if p is None or np.mean(p)<=0 else (float(np.mean(p))-x)/float(np.mean(p))
    passed=bool(reduction is not None and reduction>=.10 and improve>=math.ceil(.8*n)
                and (p is None or (persist is not None and persist>=.10)))
    return dict(candidate_mae=x,reference_mae=z,relative_reduction=reduction,
                improved_groups=improve,total_groups=n,persistence_reduction=persist,passes_numeric_rule=passed)

def forward_indices(meta):
    train=np.array([i for i,r in enumerate(meta) if r["year"]<=2011],int)
    test=np.array([i for i,r in enumerate(meta) if r["previous_year"]>=2012],int)
    return train,test

def fold(meta,designs,y,tr,te,group):
    mt,mv=subset(meta,tr),subset(meta,te)
    wt=weights(mt,group); res={"P0":loss(mv,y[te],np.zeros(len(te)),group)}
    directions={}
    for name,X in designs.items():
        model=fit(X[tr],y[tr],wt); pred=predict(model,X[te])
        res[name]=loss(mv,y[te],pred,group)
        directions[name]=dict(zip(FEATURES[name],[int(v) for v in np.sign(model["beta"])]))
    return res,directions

def evaluate_artificial(meta,features,y,group="region250",compound=True):
    # Scientific inputs are deliberately not accepted by this stage.
    if not meta or any(r.get("synthetic") is not True or
                       not str(r.get("site","")).startswith("SYNTH_") or
                       r.get("method")!="synthetic" for r in meta):
        raise Hold("synthetic driver only; real panel ingestion not implemented")
    support=gate(meta,group)
    y=np.asarray(y,float)
    if y.shape!=(len(meta),) or not np.isfinite(y).all():
        raise Hold("incomplete response")
    names=list(FEATURES) if compound else ["M0","M1","M2"]
    designs={k:design(meta,features,FEATURES[k]) for k in names}
    labels=np.array([r[group] for r in meta])
    folds={}
    for g in sorted(set(labels)):
        tr=np.flatnonzero(labels!=g);te=np.flatnonzero(labels==g)
        assert not set(labels[tr])&set(labels[te])
        mae,d=fold(meta,designs,y,tr,te,group)
        folds[g]=dict(mae=mae,coefficient_signs=d,test_rows=len(te))
    get=lambda k:[f["mae"][k] for f in folds.values()]
    result=dict(support=support,folds=folds,mean_mae={k:float(np.mean(get(k))) for k in ["P0"]+names},
                M2_vs_M1=comparison(get("M2"),get("M1"),get("P0")))
    if compound: result["M3_vs_M2"]=comparison(get("M3"),get("M2"))
    tr,te=forward_indices(meta)
    def represented(ix):
        return {g:len({meta[i]["year"] for i in ix if labels[i]==g}) for g in sorted(set(labels[ix]))}
    fw=dict(train_group_years=represented(tr),test_group_years=represented(te),
            omitted_boundary_rows=len(meta)-len(tr)-len(te))
    if len(fw["train_group_years"])>=2 and len(fw["test_group_years"])>=2:
        mae,d=fold(meta,designs,y,tr,te,group)
        fw.update(status="COMPUTED_SYNTHETIC",mae=mae,coefficient_signs=d,
                  M2_beats_M1_and_P0=bool(mae["M2"]<mae["M1"] and mae["M2"]<mae["P0"]))
        if compound:fw["M3_beats_M2"]=bool(mae["M3"]<mae["M2"])
    else:fw["status"]="SUPPORT_HOLD"
    result["forward"]=fw
    return result

def artificial(seed=20261206):
    rng=np.random.default_rng(seed); meta=[]; features=defaultdict(list); response=[]
    for g in range(6):
        for s in range(1+(g==0)):
            n=14
            sic=rng.uniform(-.15,.15,n)
            sst=rng.uniform(-.5,.5,n)
            sss=rng.uniform(-.35,.35,n)
            mass=rng.uniform(.05,.95,n)
            # Artificial response: known incremental SSS and compound signal.
            productivity=1+1.4*sss+.60*(mass-.5)
            assert (productivity>=0).all() and (productivity<=2).all()
            for i in range(1+(g==0 and s==1),n):
                meta.append(dict(site=f"SYNTH_{g}_{s}",method="synthetic",
                    region250=f"R{g}",region600="G01" if g<2 else f"G{g}",
                    sector=f"S{g//2}",year=2005+i,previous_year=2004+i,synthetic=True))
                for key,arr in (("sic",sic),("sst",sst),("sss",sss),("compound",mass)):
                    features[key+"_prev"].append(float(arr[i-1]))
                    features[key+"_change"].append(float(arr[i]-arr[i-1]))
                response.append(float(productivity[i]-productivity[i-1]))
    return meta,dict(features),np.array(response)

def selftest():
    checks=[]
    def check(name,condition):
        assert bool(condition),name
        checks.append(name)
    def held(name,fun):
        try:fun()
        except Hold:checks.append(name);return
        raise AssertionError(name+" unexpectedly passed")
    m,f,y=artificial()
    g=gate(m)
    check("six_regions_three_sectors",g["groups"]==6 and g["sectors"]==3 and g["group_year_pairs"]==78)
    w=weights(m,"region250")
    check("weights_normalized",np.isclose(w.sum(),1))
    check("equal_region_and_site_weights",all(np.isclose(sum(v for r,v in zip(m,w) if r["region250"]==f"R{i}"),1/6) for i in range(6)) and all(np.isclose(sum(v for r,v in zip(m,w) if r["site"]==f"SYNTH_0_{i}"),1/12) for i in (0,1)))
    held("reject_four_regions",lambda:gate([r for r in m if r["region250"] in ("R0","R1","R2","R3")]))
    bad=deepcopy(m)
    for r in bad:r["sector"]="S"+str(int(r["region250"][1:])%2)
    held("reject_two_sectors",lambda:gate(bad))
    held("reject_duplicate",lambda:gate(m+[m[0]]))
    bad=deepcopy(m);bad[0]["previous_year"]-=1
    held("reject_nonconsecutive",lambda:gate(bad))
    bad=deepcopy(m);bad[0]["region600"]="split"
    held("reject_geographic_drift",lambda:gate(bad))
    held("reject_insufficient_group_years",lambda:gate([r for r in m if r["region250"]!="R0" or r["year"]<2010]))
    bad=deepcopy(m);bad[0]["synthetic"]=False
    held("reject_non_synthetic_before_model",lambda:evaluate_artificial(bad,f,y))
    bad=deepcopy(f);bad["sss_prev"][0]=float("nan")
    held("reject_nonfinite_feature",lambda:evaluate_artificial(m,bad,y))
    X=np.array([[-1,7],[1,7]],float);Y=np.array([-2,2],float)
    model=fit(X,Y,np.array([.5,.5]))
    check("ridge_exact_solution_constant_feature",np.allclose(model["beta"],[2/1.1,0]) and model["intercept"]==0)
    check("constant_training_column_no_test_extrapolation",np.allclose(predict(model,[[1,1e30]]),[2/1.1]))
    mu=model["mean"].copy()
    predict(model,[[1e12,-1e12]])
    check("heldout_prediction_does_not_change_training_scaling",np.array_equal(mu,model["mean"]))
    tr,te=forward_indices(m)
    check("forward_pair_no_boundary_crossing",max(m[i]["year"] for i in tr)==2011 and min(m[i]["previous_year"] for i in te)==2012 and len(m)-len(tr)-len(te)==7)
    check("merged_region_group_mapping",gate(m,"region600")["groups"]==5 and {r["region250"] for r in m if r["region600"]=="G01"}=={"R0","R1"})
    null=evaluate_artificial(m,f,np.zeros_like(y))
    check("zero_null_no_spurious_success",not null["M2_vs_M1"]["passes_numeric_rule"] and not null["M3_vs_M2"]["passes_numeric_rule"])
    a=evaluate_artificial(m,f,y)
    b=evaluate_artificial(m,f,y,"region600")
    check("injected_salinity_signal_primary",a["M2_vs_M1"]["passes_numeric_rule"])
    check("injected_compound_signal_secondary",a["M3_vs_M2"]["passes_numeric_rule"])
    check("merged_fold_retains_injected_signal",b["M2_vs_M1"]["passes_numeric_rule"] and b["M3_vs_M2"]["passes_numeric_rule"])
    check("forward_signal_direction",a["forward"]["M2_beats_M1_and_P0"] and a["forward"]["M3_beats_M2"])
    c=evaluate_artificial(m,f,y,compound=False)
    check("secondary_not_required_for_primary",c["M2_vs_M1"]==a["M2_vs_M1"] and "M3" not in c["mean_mae"])
    return dict(status="SYNTHETIC_SOFTWARE_TESTS_PASSED",checks=checks,n_checks=len(checks),
                artificial_250=a,artificial_600=b,
                real_eligible_regions=0,real_model_fitted=False,
                limitation="Artificial signals verify arithmetic only. No real-data loader or source eligibility approval.")

if __name__=="__main__":
    r=selftest()
    if len(sys.argv)>1:
        out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
        (out/"receipt.json").write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print("STAGE11_SYNTHETIC",json.dumps({k:v for k,v in r.items() if k not in ("artificial_250","artificial_600")}),flush=True)
    for key in ("artificial_250","artificial_600"):
        a=r[key]
        print(key,json.dumps({k:v for k,v in a.items() if k!="folds"}),flush=True)
