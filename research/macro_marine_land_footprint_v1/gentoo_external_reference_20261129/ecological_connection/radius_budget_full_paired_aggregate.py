"""Aggregate exact all-coast paired-search shards.
No fitting, threshold selection, or independent-model inference.
Preserve unconditional transitions and conditional shift denominator.
Within mixed original blocks compare recorded vs other labels on equal
block support; other means no recorded label, not confirmed absence.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
def main(shards,roster,out):
    out.mkdir(exist_ok=True,parents=True)
    wanted=set(json.loads((roster/"roster.json").read_text())["sets"]["expanded"])
    frames=[];models=[];receipts=[];support=None
    for p in sorted(shards.iterdir()):
        r=json.loads((p/"receipt.json").read_text())
        assert r["status"]=="EXECUTED" and len(r["models"])==9 and r["recorded"]==108
        assert max(r["legacy_max_error"],r["recorded_paired_max_error"])<1e-8
        receipts.append(r);models+=r["models"]
        s=pd.read_csv(p/"support.csv")
        if support is None:support=s
        else:pd.testing.assert_frame_equal(s,support)
        d=pd.read_csv(p/"tile_transitions.csv.gz")
        assert len(d)==r["n_rows"] and set(d.model)==set(r["models"])
        frames.append(d)
    assert len(receipts)==3 and len(models)==len(set(models))==27 and set(models)==wanted
    d=pd.concat(frames,ignore_index=True)
    k=["model","institution","period","multiplier"]
    assert not d.duplicated(["tile"]+k).any() and d.groupby("tile").size().eq(27*2*3).all()
    assert d.groupby(k).tile.nunique().nunique()==1
    assert len(d[d.recorded].tile.unique())==108 and d.institution.nunique()==16
    assert np.allclose(d[["both","lo_only","hi_only","neither"]].sum(1),1,atol=1e-10,rtol=0)
    assert np.allclose(d.wide_lo,d.both+d.lo_only,atol=1e-10,rtol=0)
    assert np.allclose(d.wide_hi,d.both+d.hi_only,atol=1e-10,rtol=0)
    assert np.allclose(d.both,d.farther+d.nearer+d.tie,atol=1e-10,rtol=0)
    met=[v for v in d if v not in ["tile","block","recorded"]+k]
    def derived(a):
        a=a.copy()
        a["availability_delta"]=a.wide_hi-a.wide_lo
        a["local_delta"]=a.a100_hi-a.a100_lo
        a["gain_delta"]=(a.wide_hi-a.a100_hi)-(a.wide_lo-a.a100_lo)
        for v in ("shift_sum","farther","nearer","tie"):
            a["cond_"+v]=a[v]/a.both.replace(0,np.nan)
        return a
    bc=d[["tile","block","recorded"]].drop_duplicates().groupby(["block","recorded"]).size().unstack(fill_value=0)
    mixed=bc.index[(bc[True]>0)&(bc[False]>0)]
    pieces=[];results=[]
    for group,x in [("all",d),("recorded",d[d.recorded]),("other",d[~d.recorded]),("mixed_recorded",d[d.recorded&d.block.isin(mixed)]),("mixed_other",d[~d.recorded&d.block.isin(mixed)])]:
        for w in ("tile_equal","block_equal"):
            by=x.groupby(k,as_index=False)[met].mean() if w=="tile_equal" else x.groupby(k+["block"],as_index=False)[met].mean().groupby(k,as_index=False)[met].mean()
            by=derived(by);by["group"]=group;by["weighting"]=w
            by["tiles"]=x.tile.nunique();by["blocks"]=x.block.nunique()
            pieces.append(by)
            for (p,f),z in by.groupby(["period","multiplier"]):
                assert len(z)==27
                vals=[v for v in z if v in met or v.endswith("_delta") or v.startswith("cond_")]
                summary=dict(group=group,weighting=w,period=p,multiplier=float(f),tiles=int(z.tiles.iloc[0]),blocks=int(z.blocks.iloc[0]),models=27)
                for v in vals:
                    a=z[v].dropna();summary[v]=float(a.mean()) if len(a) else None
                for v in ("availability_delta","cond_shift_sum","gain_delta"):
                    a=z.dropna(subset=[v]);s=a.groupby("institution")[v].mean()
                    summary[v+"_defined_models"]=len(a)
                    summary[v+"_positive_models"]=int((a[v]>1e-9).sum())
                    summary[v+"_negative_models"]=int((a[v]< -1e-9).sum())
                    summary[v+"_institution_equal"]=float(s.mean()) if len(s) else None
                    summary[v+"_leave_institution_range"]=[float(min(s.drop(i).mean() for i in s.index)),float(max(s.drop(i).mean() for i in s.index))] if len(s)>1 else None
                results.append(summary)
    a=pd.concat(pieces,ignore_index=True);a.to_csv(out/"model_transitions.csv",index=False)
    # Equal-block contrasts in unconditional quantities; conditional distances
    # have different selected denominators and are descriptive only.
    matched=[]
    z=a[(a.weighting=="block_equal")&a.group.isin(["mixed_recorded","mixed_other"])]
    key=["model","institution","period","multiplier"]
    cols=["availability_delta","gain_delta","cond_shift_sum"]
    for (p,f),g in z.groupby(["period","multiplier"]):
        lo=g[g.group=="mixed_other"].set_index(key);hi=g[g.group=="mixed_recorded"].set_index(key).reindex(lo.index)
        assert len(lo)==len(hi)==27
        diff=hi[cols]-lo[cols]
        matched.append(dict(period=p,multiplier=float(f),blocks=len(mixed),recorded_tiles=int(bc.loc[mixed,True].sum()),other_tiles=int(bc.loc[mixed,False].sum()),difference={v:float(diff[v].mean()) if diff[v].notna().any() else None for v in cols},defined={v:int(diff[v].notna().sum()) for v in cols},positive={v:int((diff[v]>1e-9).sum()) for v in cols}))
    support.to_csv(out/"support.csv",index=False)
    rec=dict(status="EXECUTED",models=27,institutions=16,receipts=receipts,results=results,matched=matched,limits="All-coast context; no confirmed absence label, no causal comparison. Conditional displacement only among jointly matched reference vectors. No physiological radius or global climate extinction.")
    (out/"summary.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("FULL_PAIRED_RESULT",json.dumps(dict(results=[z for z in results if z["group"] in ("all","recorded") and z["period"]=="2081-2100"],matched=[z for z in matched if z["period"]=="2081-2100"]),allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
