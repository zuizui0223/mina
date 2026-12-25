"""Finalize recorded breeding-tile evidence from two successful paired-query artifacts.
No new climate matching, no tuning. Compare only exactly matched 108 tiles.
All distance summaries remain conditional on joint climate-analogue presence.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
def leaveout(v):
    v=np.asarray(v,float)
    if len(v)<2:return [None,None]
    z=(v.sum()-v)/(len(v)-1)
    return [float(z.min()),float(z.max())]
def main(p300,p1000,out):
    out.mkdir(parents=True,exist_ok=True)
    a=pd.read_csv(p300/"model_transitions.csv")
    b=pd.read_csv(p1000/"model_transitions.csv")
    a=a[a.group=="recorded"].copy(); b=b[b.group=="recorded"].copy()
    key=["model","institution","period","multiplier","weighting"]
    assert not a.duplicated(key).any() and not b.duplicated(key).any()
    assert a.model.nunique()==b.model.nunique()==27
    assert a.institution.nunique()==b.institution.nunique()==16
    assert a.n_tiles.eq(108).all() and b.n_tiles.eq(108).all()
    assert a.n_blocks.eq(13).all() and b.n_blocks.eq(13).all()
    sa=pd.read_csv(p300/"support.csv");sb=pd.read_csv(p1000/"support.csv")
    assert set(sa.loc[sa.eligible&sa.recorded,"tile"])==set(sb.loc[sb.eligible&sb.recorded,"tile"])
    j=a.merge(b,on=key,validate="one_to_one",suffixes=("_300","_1000"))
    assert len(j)==len(a)==len(b)
    for k in ["a100_lo","a100_hi","a300_lo","a300_hi"]:
        assert np.allclose(j[k+"_300"],j[k+"_1000"],rtol=0,atol=1e-10),k
    rows=[];models=[]
    for cap,d in [(300,a),(1000,b)]:
        d=d.copy()
        for sc in ["lo","hi"]:
            d["gain_"+sc]=d["wide_"+sc]-d["a100_"+sc]
            d["recovery_"+sc]=d["gain_"+sc]/(1-d["a100_"+sc]).replace(0,np.nan)
            d["displacement_"+sc]=d["gain_"+sc]/d["wide_"+sc].replace(0,np.nan)
        assert np.allclose(d.both+d.lo_only+d.hi_only+d.neither,1,atol=1e-9)
        assert np.allclose(d.wide_lo,d.both+d.lo_only,atol=1e-9)
        assert np.allclose(d.wide_hi,d.both+d.hi_only,atol=1e-9)
        assert (d[["gain_lo","gain_hi"]]>=-1e-10).all().all()
        d["cap_km"]=cap;models.append(d)
        for (period,f,w),z in d.groupby(["period","multiplier","weighting"]):
            assert len(z)==27
            for metric in ("wide","gain","recovery","displacement"):
                v=z.dropna(subset=[metric+"_lo",metric+"_hi"]).copy()
                if len(v)==0:continue
                v["delta"]=v[metric+"_hi"]-v[metric+"_lo"]
                inst=v.groupby("institution").delta.mean()
                rows.append(dict(cap_km=cap,period=period,multiplier=float(f),weighting=w,metric=metric,moderate=float(v[metric+"_lo"].mean()),high=float(v[metric+"_hi"].mean()),delta=float(v.delta.mean()),negative=int((v.delta< -1e-12).sum()),positive=int((v.delta>1e-12).sum()),n_paired=len(v),n_excluded=27-len(v),institution_equal_delta=float(inst.mean()),institution_loo=leaveout(inst)))
    pd.concat(models,ignore_index=True).to_csv(out/"recorded_model_metrics.csv",index=False)
    pd.DataFrame(rows).to_csv(out/"recorded_paired_contrasts.csv",index=False)
    print("RECORDED_PRIMARY",json.dumps([r for r in rows if r["period"]=="2081-2100" and r["multiplier"]==1],allow_nan=False),flush=True)
    print("RECORDED_BLOCK_SENSITIVITY",json.dumps([r for r in rows if r["period"]=="2081-2100" and r["weighting"]=="block_equal"],allow_nan=False),flush=True)
    print("RECORDED_CROSS_CAP_REPLAY",json.dumps(dict(tiles=108,blocks=13,models=27,institutions=16,rows=len(j))),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
