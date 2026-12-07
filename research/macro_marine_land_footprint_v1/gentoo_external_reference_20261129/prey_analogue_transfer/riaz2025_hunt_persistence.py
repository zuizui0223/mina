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
                     "past_fraction":float((1+pre[k-1])/(2+k-1))}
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
def fit(train,cols,lam):
    X=train[cols].to_numpy(float);y=train.Y.to_numpy(float);w=weights(train)
    mu=np.sum(w[:,None]*X,axis=0);sd=np.sqrt(np.sum(w[:,None]*(X-mu)**2,axis=0))
    const=sd<=1e-12;sd[const]=1.
    # binary H remains 0/1; intercept unpenalized.
    if "H" in cols:
        j=cols.index("H");mu[j]=0;sd[j]=1;const[j]=False
    Z=(X-mu)/sd;Z[:,const]=0
    Z=np.column_stack([np.ones(len(y)),Z]);R=np.diag([0.]+[lam]*len(cols))
    def objective(b):
        z=Z@b;return float(w@(np.logaddexp(0,z)-y*z)+.5*b@R@b)
    b=np.zeros(Z.shape[1]);p=np.clip(w@y,1e-6,1-1e-6);b[0]=np.log(p/(1-p))
    for it in range(80):
        z=Z@b;p=expit(z);grad=Z.T@(w*(p-y))+R@b
        if np.max(np.abs(grad))<1e-10:break
        h=Z.T@((w*p*(1-p))[:,None]*Z)+R
        step=np.linalg.solve(h,grad);a=1.;old=objective(b)
        while a>1e-10 and objective(b-a*step)>old+1e-13:a*=.5
        b-=a*step
    err=np.max(np.abs(Z.T@(w*(expit(Z@b)-y))+R@b))
    check(err<1e-7,"Ridge optimizer convergence")
    return b,mu,sd,const,float(err)
def predict(model,test,cols,forced=None):
    b,mu,sd,const,err=model
    X=test[cols].to_numpy(float).copy()
    if forced is not None:X[:,cols.index("H")]=forced
    Z=(X-mu)/sd;Z[:,const]=0
    return b[0]+Z@b[1:]
def loss(z,y):return np.logaddexp(0,z)-y*z
def evaluate(train,test,lam):
    a=fit(train,B,lam);b=fit(train,B+["H"],lam)
    za=predict(a,test,B);zb=predict(b,test,B+["H"])
    y=test.Y.to_numpy(float);w=weights(test)
    l0=loss(za,y);l1=loss(zb,y)
    contrast=expit(predict(b,test,B+["H"],1))-expit(predict(b,test,B+["H"],0))
    # Both labels required within trip for conditional descriptive contrast.
    obs=[]
    for (bid,trip),g in test.groupby(["ID","Trip"]):
        if g.H.nunique()==2:obs.append((bid,float(g[g.H==1].Y.mean()-g[g.H==0].Y.mean())))
    rr=pd.DataFrame(obs,columns=["ID","difference"])
    gd={}
    for label,mask in [("le90",test.gap_seconds.to_numpy()<=90),("gt90",test.gap_seconds.to_numpy()>90)]:
        gd[label]={"pairs":int(mask.sum()),"gain":float(w[mask]@(l0[mask]-l1[mask])/w[mask].sum()) if mask.any() else None}
    return {"mse_B":float(w@l0),"mse_BH":float(w@l1),"gain":float(w@(l0-l1)),"H_slope":float(b[0][-1]),"model_probability_difference":float(w@contrast),"observed_trip_equal_difference":float(rr.groupby("ID").difference.mean().mean()) if len(rr) else None,"n_trips_both_previous_states":len(rr),"optimizer_max_gradient":max(a[-1],b[-1]),"gap_descriptive":gd}
def main():
    data,meta=prepare()
    if not all(x["gate_pass"] for x in meta.values()):
        d={"status":"SUPPORT_HOLD","support":meta,"effect_estimates_computed":False}
        dump("result.json",d);emit("RIAZ_PERSISTENCE_RESULT",d);return
    panels={};detail={}
    for sea,d in zip(SEAS,data):
        panels[sea]={};detail[sea]={}
        for lam in LAMS:
            fs=[]
            for bid in sorted(d.ID.unique()):
                g=evaluate(d[d.ID!=bid],d[d.ID==bid],lam)
                # No identity labels exported; stable index within fold roster.
                fs.append(g)
            v=np.array([x["gain"] for x in fs]);n=len(v)
            omissions=(v.sum()-v)/(n-1)
            b0=np.mean([x["mse_B"] for x in fs]);b1=np.mean([x["mse_BH"] for x in fs])
            obs=[x["observed_trip_equal_difference"] for x in fs if x["observed_trip_equal_difference"] is not None]
            h={"birds":n,"B_logloss":float(b0),"BH_logloss":float(b1),"mean_gain":float(v.mean()),"relative_reduction":float(v.mean()/b0),"positive_birds":int((v>0).sum()),
            "omission_range":[float(omissions.min()),float(omissions.max())],"positive_H_slopes":sum(x["H_slope"]>0 for x in fs),
            "H_slope_range":[min(x["H_slope"] for x in fs),max(x["H_slope"] for x in fs)],
            "mean_model_probability_difference":float(np.mean([x["model_probability_difference"] for x in fs])),
            "mean_observed_trip_equal_difference":float(np.mean(obs)) if obs else None,"n_birds_observed_contrast":len(obs),
            "max_optimizer_gradient":max(x["optimizer_max_gradient"] for x in fs)}
            check(abs((b0-b1)-v.mean())<1e-12,"Gain arithmetic")
            panels[sea][str(lam)]=h;detail[sea][str(lam)]=fs
    gates={}
    for sea in SEAS:
        x=panels[sea]["0.1"];gates[sea]=bool(all(v["mean_gain"]>0 for v in panels[sea].values()) and x["positive_birds"]*3>=2*x["birds"] and x["omission_range"][0]>0 and x["positive_H_slopes"]==x["birds"])
    temporal=evaluate(data[0],data[1],.1)
    d={"status":"BEHAVIORAL_PERSISTENCE_EXECUTED","support":meta,"panels":panels,"gates":gates,"both_seasons_pass":all(gates.values()),"temporal_transfer_2019_20_to_2021_22":temporal,"effect_estimates_computed":True,"limits":"Past-only recorded hunting attempt state; no confirmed prey captures, prey observation, causal abundance contrast or climate response. 2020/21 excluded."}
    dump("result.json",d);dump("fold_summaries.json",detail);emit("RIAZ_PERSISTENCE_RESULT",d)
try:main()
except Exception as e:
    d={"status":"EXECUTION_HOLD","error":str(e)[:300],"effect_estimates_computed":False};dump("hold.json",d);emit("RIAZ_PERSISTENCE_HOLD",d);raise
