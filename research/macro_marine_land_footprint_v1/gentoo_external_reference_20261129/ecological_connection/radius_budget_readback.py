"""Audit fixed radius curves, matched-support mobility gains and paired scenario signs."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
METRICS=["access","baseline","loss","recoverable","none_cap"]
def main(root):
    s=pd.read_csv(root/"support.csv")
    by=pd.read_csv(root/"model_summary.csv")
    assert by.model.nunique()==27 and by.institution.nunique()==16
    assert ((by.loss-by.recoverable-by.none_cap).abs().dropna()<1e-9).all()
    q=by[(by.native_gate==False)&by.group.isin(["all","recorded"])].copy()
    keys=["group","model","institution","scenario","period","multiplier"]
    R=sorted(q.radius_km.unique())
    cap=max(R)
    w=q.pivot(index=keys,columns="radius_km",values="access").reset_index()
    assert (np.diff(w[R].to_numpy(),axis=1)>=-1e-9).all()
    for r in [150,300,500,1000]:
        if r<=cap:
            w["gain_100_"+str(r)]=w[r]-w[100]
            w["recovered_fraction_100_"+str(r)]=w["gain_100_"+str(r)]/(1-w[100]).replace(0,np.nan)
    w["no_analogue_cap"]=1-w[cap]
    metrics=[x for x in w.columns if isinstance(x,str) and (x.startswith("gain_") or x.startswith("recovered_") or x=="no_analogue_cap")]
    idx=["group","model","institution","period","multiplier"]
    z=w[w.scenario=="ssp585"].merge(w[w.scenario=="ssp245"],on=idx,validate="one_to_one",suffixes=("_hi","_lo"))
    for k in metrics:z["delta_"+k]=z[k+"_hi"]-z[k+"_lo"]
    out=[]
    for (g,p,f),v in z.groupby(["group","period","multiplier"]):
        for k in metrics:
            d=v["delta_"+k]
            inst=v.assign(delta=d).groupby("institution").delta.mean()
            out.append(dict(group=g,period=p,multiplier=float(f),metric=k,moderate=float(v[k+"_lo"].mean()),high=float(v[k+"_hi"].mean()),delta=float(d.mean()),negative_models=int((d<0).sum()),positive_models=int((d>0).sum()),negative_institutions=int((inst<0).sum()),positive_institutions=int((inst>0).sum()),equal_institution_delta=float(inst.mean()),n_models=int(d.notna().sum())))
    pd.DataFrame(out).to_csv(root/"mobility_contrasts.csv",index=False)
    summary=by.groupby(["group","native_gate","scenario","period","multiplier","radius_km"],as_index=False).agg(**{k:(k,"mean") for k in METRICS},n_tiles=("n_tiles","min"),n_conditional=("n_conditional","min"))
    # Preserve the full summaries as CSV; print compact, inspectable primary results.
    primary=summary[(summary.native_gate==False)&summary.group.isin(["all","recorded"])&(summary.multiplier==1)&summary.radius_km.isin([50,100,150,300,500,1000])]
    print("RADIUS_PRIMARY",primary.to_json(orient="records"),flush=True)
    print("MOBILITY_CONTRASTS",json.dumps([x for x in out if x["period"]=="2081-2100"],allow_nan=False),flush=True)
    print("NATIVE_GATE",summary[(summary.native_gate==True)&(summary.group=="recorded")&(summary.period=="2081-2100")&(summary.multiplier==1)].to_json(orient="records"),flush=True)
    if "legacy_matched" in s.columns:
        # Read only needed columns and collapse fixed radius increments on identical tile support.
        use=["tile","model","institution","scenario","period","multiplier","radius_km","access"]
        d=pd.read_csv(root/"tile_radius.csv.gz",usecols=use)
        good=set(s.loc[s.eligible&s.legacy_matched,"tile"])
        d=d[d.tile.isin(good)&d.radius_km.isin([100,300,cap])]
        d=d.merge(s[["tile","recorded_any"]],on="tile",validate="many_to_one")
        frames=[]
        for name,mask in [("all",np.ones(len(d),bool)),("recorded",d.recorded_any)]:
            v=d[mask].groupby(["model","institution","scenario","period","multiplier","radius_km"],as_index=False).access.mean()
            v["group"]=name
            frames.append(v)
        matched=pd.concat(frames,ignore_index=True)
        matched.to_csv(root/"legacy_matched_radius.csv",index=False)
        print("MATCHED_PRIMARY",matched[(matched.multiplier==1)&(matched.period=="2081-2100")].groupby(["group","scenario","radius_km"]).access.mean().to_json(),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]))
