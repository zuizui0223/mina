"""One frozen behavioral endpoint, original observed dive order only."""
import sys,json,math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
def emit(k,v):
    print(k+" "+json.dumps(v,allow_nan=False,separators=(",",":")),flush=True)
def dump(n,v):
    (out/n).write_text(json.dumps(v,indent=2,allow_nan=False)+"\n")
def check(x,msg):
    if not x:raise ValueError(msg)
B=["gap","elapsed","prior_dur","prior_dep","prior_lat","prior_lon","utc_sin","utc_cos","past_fraction"]
SEAS=["2019/20","2021/22"]; LAMS=(.03,.1,.3)
def weights(d):
    counts=d.groupby(["ID","Trip"])["Trip"].transform("size").to_numpy(float)
    trips=d.groupby("ID").Trip.transform("nunique").to_numpy(float)
    w=1/(counts*trips);return w/w.sum()
def prepare():
    d=pd.read_csv(sys.argv[1],dtype={"ID":str,"Trip":str,"Year":str})
    check(len(d)==20342+49021 and d.ID.nunique()==41,"Pinned source cohort mismatch")
    check(not d[["Year","ID","Trip","start"]].duplicated().any(),"Duplicate time key")
    r=[];metadata={}
    for sea in SEAS:
        d0=d[d.Year==sea];neg=0;invalid=0;warmup=0;prior=[]
        for (bid,tid),g in d0.groupby(["ID","Trip"],sort=True):
            g=g.sort_values("start",kind="stable").reset_index(drop=True)
            v=g[["start","dur","dep","lat","lon","hunt"]].to_numpy(float)
            ok=np.isfinite(v).all(axis=1)&(v[:,1]>0)&(v[:,2]>=0)&(v[:,3]>=-90)&(v[:,3]<=-45)&(np.abs(v[:,4])<=180)&(v[:,5]>=0)&(v[:,5]==np.floor(v[:,5]))
            H=v[:,5]>4
            pre=np.r_[0,np.cumsum(H)]
            past_hunts=np.r_[0.,np.cumsum(v[:,5])];past_seconds=np.r_[0.,np.cumsum(v[:,1])]
            # k >=6 gives preceding dive and >=5 earlier recorded dives.
            warmup+=min(len(v),6)
            for k in range(6,len(v)):
                if not (ok[:k+1].all()):invalid+=1;continue
                t=v[k,0];last=v[k-1];gap=t-(last[0]+last[1])
                if gap<0:neg+=1;continue
                ang=2*np.pi*((t%86400)/86400)
                row={"Year":sea,"ID":bid,"Trip":tid,"Y":int(H[k]),"H":int(H[k-1]),
                     "gap_seconds":float(gap),"gap":float(np.log1p(gap)),"elapsed":float(np.log1p(t-v[0,0])),
                     "prior_dur":float(np.log1p(last[1])),"prior_dep":float(np.log1p(last[2])),
                     "prior_lat":float(last[3]),"prior_lon":float(last[4]),"utc_sin":float(np.sin(ang)),"utc_cos":float(np.cos(ang)),
                     "past_fraction":float((1+pre[k-1])/(2+k-1)),
                     "count":float(v[k,5]),"exposure":float(v[k,1]/60),
                     "current_dur":float(np.log1p(v[k,1])),"current_dep":float(np.log1p(v[k,2])),
                     "current_dur2":float(np.log1p(v[k,1])**2),"current_dep2":float(np.log1p(v[k,2])**2),
                     "earlier_rate":float(np.log1p(60*past_hunts[k-1]/past_seconds[k-1])),
                     "lag_rate":float(np.log1p(60*last[5]/last[1]))}
                prior.append(row)
        df=pd.DataFrame(prior)
        check(not df.empty,"No pairs")
        gs=[]
        for bid,g in df.groupby("ID"):
            if len(g)>=100 and g.Trip.nunique()>=2 and g.Y.nunique()==2 and g.H.nunique()==2:gs.append(bid)
        admitted=df[df.ID.isin(gs)].copy().reset_index(drop=True)
        metadata[sea]={"source_rows":len(d0),"raw_pairs":len(df),"initial_six_per_trip_excluded":warmup,"negative_gap_excluded":neg,"invalid_flags_excluded":invalid,"ids_before":df.ID.nunique(),"admitted_ids":len(gs),"admitted_trips":int(admitted[["ID","Trip"]].drop_duplicates().shape[0]),"admitted_pairs":len(admitted),"pairs_gap_le90":int((admitted.gap_seconds<=90).sum()),"pairs_gap_gt90":int((admitted.gap_seconds>90).sum()),"gate_pass":len(gs)>=10}
        r.append(admitted)
    dump("support.json",metadata);emit("RIAZ_PERSISTENCE_SUPPORT",metadata)
    return r,metadata

from scipy.special import xlogy
B=B+["current_dur","current_dep","current_dur2","current_dep2","earlier_rate"]
LAG="lag_rate"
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
def main():
    data,meta=prepare()
    for sea,d,expected in zip(SEAS,data,[(19940,19,67),(48547,22,79)]):
        check((len(d),d.ID.nunique(),len(d[["ID","Trip"]].drop_duplicates()))==expected,"Original successful support not reproduced")
        check(meta[sea]["negative_gap_excluded"]==0 and meta[sea]["invalid_flags_excluded"]==0,"Unexpected exclusion")
    emit("EFFORT_RATE_SUPPORT",meta)
    panels={};detail={};gates={}
    for sea,d in zip(SEAS,data):
        panels[sea]={};detail[sea]={}
        for lam in LAMS:
            fs=[evaluate(d[d.ID!=bid],d[d.ID==bid],lam) for bid in sorted(d.ID.unique())]
            g=np.array([x["gain"] for x in fs]);N=len(g);om=(g.sum()-g)/(N-1)
            q0=float(np.mean([x["score_B"] for x in fs]));q1=float(np.mean([x["score_BL"] for x in fs]))
            check(q0>0 and abs(q0-q1-g.mean())<1e-10,"Score identity")
            slopes=[x["lag_rate_standardized_slope"] for x in fs]
            h={"birds":N,"score_B":q0,"score_BL":q1,"mean_gain":float(g.mean()),"relative_reduction":float(g.mean()/q0),
               "positive_birds":int((g>0).sum()),"omission_range":[float(om.min()),float(om.max())],
               "positive_lag_slopes":sum(x>0 for x in slopes),"lag_slope_range":[min(slopes),max(slopes)],
               "median_lag_rate_multiplier_per_training_sd":float(np.median([x["lag_rate_multiplier_per_training_sd"] for x in fs])),
               "max_optimizer_gradient":max(x["max_optimizer_gradient"] for x in fs)}
            panels[sea][str(lam)]=h;detail[sea][str(lam)]=fs
        p=panels[sea]["0.1"]
        gates[sea]=bool(all(h["mean_gain"]>0 for h in panels[sea].values()) and p["positive_birds"]*3>=2*p["birds"] and p["omission_range"][0]>0 and p["positive_lag_slopes"]==p["birds"])
    forward=evaluate(data[0],data[1],.1)
    forward["relative_reduction"]=forward["gain"]/forward["score_B"]
    result={"status":"EFFORT_CONDITIONAL_COUNT_EXECUTED","support":meta,"panels":panels,"gates":gates,"both_seasons_pass":all(gates.values()),"forward_transfer":forward,
            "limits":"Retrospective conditional association of attempt count per total underwater time with realized current effort; not capture success, bottom-time rate, swarm persistence, prospective prediction, causal effort control, climate effect, or independent replication."}
    dump("result.json",result);dump("fold_summaries.json",detail);emit("EFFORT_RATE_RESULT",result)
try:main()
except Exception as e:
    d={"status":"EXECUTION_HOLD","error":str(e)[:400],"effect_estimates_computed":False}
    dump("hold.json",d);emit("EFFORT_RATE_HOLD",d);raise
