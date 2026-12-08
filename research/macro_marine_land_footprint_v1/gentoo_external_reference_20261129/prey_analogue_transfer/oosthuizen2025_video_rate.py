"""Fixed camera-annotation intensity endpoint; no previous study re-fit."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import xlogy
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
def check(x,msg):
    if not x:raise ValueError(msg)
def dump(name,x):
    (out/name).write_text(json.dumps(x,indent=2,allow_nan=False)+"\n")
def emit(name,x):
    print(name+" "+json.dumps(x,separators=(",",":"),allow_nan=False),flush=True)
B=["gap","elapsed","prior_dur","prior_dep","utc_sin","utc_cos","past_fraction","current_dur","current_dep","current_dur2","current_dep2","earlier_rate","year2023"]
LAG="lag_rate"
LAMS=(.03,.1,.3)
def weights(d):
    sizes=d.groupby("ID").ID.transform("size").to_numpy(float)
    w=1/sizes
    return w/w.sum()
def fit_count(train,cols,lam):
    X=train[cols].to_numpy(float);y=train["count"].to_numpy(float);w=weights(train)
    exposure=train.exposure.to_numpy(float);off=np.log(exposure)
    check(np.isfinite(X).all() and (exposure>0).all() and np.isfinite(y).all(),"Invalid count design")
    mu=np.sum(w[:,None]*X,axis=0);sd=np.sqrt(np.sum(w[:,None]*(X-mu)**2,axis=0))
    const=sd<=1e-12;sd[const]=1.
    Z=(X-mu)/sd;Z[:,const]=0.;Z=np.column_stack([np.ones(len(y)),Z])
    R=np.diag([0.]+[lam]*len(cols))
    def obj(b):
        z=off+Z@b
        if z.max()>700:return float("inf")
        return float(w@(np.exp(z)-y*z)+.5*b@R@b)
    b=np.zeros(Z.shape[1]);b[0]=np.log((w@y)/(w@exposure))
    for it in range(100):
        z=off+Z@b;m=np.exp(z)
        grad=Z.T@(w*(m-y))+R@b
        if np.max(np.abs(grad))<1e-10:break
        h=Z.T@((w*m)[:,None]*Z)+R
        step=np.linalg.solve(h,grad)
        prev=obj(b);alpha=1.
        while alpha>1e-12 and obj(b-alpha*step)>prev+1e-12:alpha*=.5
        check(alpha>1e-12,"Line search failure")
        b-=alpha*step
    err=float(np.max(np.abs(Z.T@(w*(np.exp(off+Z@b)-y))+R@b)))
    check(err<1e-7,"Poisson ridge optimizer convergence")
    return b,mu,sd,const,err
def held_score(f,test,cols):
    b,mu,sd,const,err=f
    X=(test[cols].to_numpy(float)-mu)/sd;X[:,const]=0.
    z=np.log(test.exposure.to_numpy(float))+b[0]+X@b[1:]
    y=test["count"].to_numpy(float)
    check(np.isfinite(z).all() and z.max()<700,"Invalid held log mean")
    dev=np.exp(z)-y+xlogy(y,y)-y*z
    check(np.isfinite(dev).all() and dev.min()>=-1e-8,"Invalid half deviance")
    return np.maximum(dev,0)
def evaluate(train,test,lam):
    f0=fit_count(train,B,lam);f1=fit_count(train,B+[LAG],lam)
    l0=held_score(f0,test,B);l1=held_score(f1,test,B+[LAG]);w=weights(test)
    return {"score_B":float(w@l0),"score_BL":float(w@l1),"gain":float(w@(l0-l1)),
            "lag_rate_standardized_slope":float(f1[0][-1]),"lag_rate_multiplier_per_training_sd":float(np.exp(f1[0][-1])),
            "max_optimizer_gradient":max(f0[-1],f1[-1])}

def summarize(fs):
    g=np.array([x["gain"] for x in fs]);N=len(g)
    a=float(np.mean([x["score_B"] for x in fs]));b=float(np.mean([x["score_BL"] for x in fs]))
    check(abs(a-b-g.mean())<1e-10 and a>0,"Score identity or denominator")
    slopes=[x["lag_rate_standardized_slope"] for x in fs]
    h={"birds":N,"score_B":a,"score_BL":b,"mean_gain":float(g.mean()),"relative_reduction":float(g.mean()/a),
       "positive_birds":int((g>0).sum()),"omission_range":[float(((g.sum()-g)/(N-1)).min()),float(((g.sum()-g)/(N-1)).max())] if N>1 else None,
       "positive_lag_slopes":sum(v>0 for v in slopes),"lag_slope_range":[min(slopes),max(slopes)],
       "median_multiplier_per_training_sd":float(np.median([x["lag_rate_multiplier_per_training_sd"] for x in fs])),
       "max_optimizer_gradient":max(x["max_optimizer_gradient"] for x in fs)}
    return h
def main():
    d=pd.read_csv(sys.argv[1],dtype={"ID":str,"Trip":str,"Year":str})
    check(len(d)==1955 and d.ID.nunique()==37,"Original support changed")
    check(d.groupby("Year").size().to_dict()=={"2022":1449,"2023":506},"Year support changed")
    d["year2023"]=(d.Year=="2023").astype(float)
    check(np.isfinite(d[B+[LAG,"count","prior_count","exposure"]].to_numpy(float)).all(),"Nonfinite source")
    check((d.exposure>0).all() and (d["count"]>=0).all() and (d.prior_count>=0).all(),"Invalid count/exposure")
    cand=[];eligible=[]
    for bid,g in d.groupby("ID"):
        n=len(g);var=(g["count"]>0).nunique()==2 and (g.prior_count>0).nunique()==2
        if n>=20:cand.append(bid)
        if n>=20 and var:eligible.append(bid)
    check(len(cand)==29,"Original candidate label count changed")
    a=d[d.ID.isin(eligible)].copy()
    years={s:{"pairs":len(g),"birds":int(g.ID.nunique())} for s,g in a.groupby("Year")}
    support={"raw_pairs":len(d),"raw_ids":int(d.ID.nunique()),"candidate_ge20":len(cand),"eligible_ids":len(eligible),"eligible_pairs":len(a),"by_year":years}
    dump("support.json",support);emit("OW_RATE_SUPPORT",support)
    if len(eligible)<10:
        z={"status":"PREFIT_SUPPORT_HOLD","support":support,"effect_estimates_computed":False}
        dump("result.json",z);emit("OW_RATE_RESULT",z);return
    panels={};details={}
    for lam in LAMS:
        fs=[]
        for bid in sorted(eligible):
            test=a[a.ID==bid];train=a[a.ID!=bid]
            check(test.Year.nunique()==1,"Ambiguous year")
            f=evaluate(train,test,lam)
            f["year"]=str(test.Year.iloc[0]);f["pairs"]=len(test);fs.append(f)
        detail={s:summarize([f for f in fs if f["year"]==s]) for s in sorted(years)}
        panels[str(lam)]={"pooled":summarize(fs),"by_year":detail};details[str(lam)]=fs
    p=panels["0.1"]["pooled"];gates={
       "pooled_all_penalties_positive":all(x["pooled"]["mean_gain"]>0 for x in panels.values()),
       "pooled_two_thirds_positive":p["positive_birds"]*3>=2*p["birds"],
       "pooled_omissions_positive":p["omission_range"][0]>0,
       "pooled_all_slopes_positive":p["positive_lag_slopes"]==p["birds"],
       "both_year_means_positive":set(years)=={"2022","2023"} and all(x["mean_gain"]>0 for x in panels["0.1"]["by_year"].values())}
    if years.get("2022",{}).get("birds",0)>=10 and years.get("2023",{}).get("birds",0)>=8:
        f=evaluate(a[a.Year=="2022"],a[a.Year=="2023"],.1)
        f["relative_reduction"]=f["gain"]/f["score_B"];f["status"]="EXECUTED"
    else:f={"status":"SUPPORT_HOLD","minimum_train_ids":10,"minimum_test_ids":8}
    z={"status":"VIDEO_RATE_EXECUTED","support":support,"panels":panels,"gates":gates,"all_gates_pass":bool(all(gates.values())),"forward_2022_to_2023":f,
       "limits":"Observed annotated events include head strikes, not confirmed ingestion; current effort conditioning retrospective; not swarm, independent prey field, climate or demographic effect. Potential overlap with Schoombie data, distinct measurement from Riaz."}
    dump("result.json",z);dump("fold_summaries.json",details);emit("OW_RATE_RESULT",z)
try:main()
except Exception as e:
    z={"status":"HOLD","error":str(e)[:400],"effect_estimates_computed":False}
    dump("hold.json",z);emit("OW_RATE_HOLD",z);raise
