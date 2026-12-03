"""Direct 75km conditional-radius sensitivity, comparing common eligible tiles.
Do not infer a pure mapping effect: query and candidate cell sets can differ.
No outcome-based filtering, no significance test treating models as iid.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
K=["model","institution","period","multiplier"]
def read(root,strict):
    frames=[];receipts=[];sup=None
    for p in sorted(root.iterdir()):
        r=json.loads((p/"receipt.json").read_text())
        assert r["status"]=="EXECUTED" and len(r["models"])==9
        assert r["tiles"]==(1124 if strict else 1346) and r["recorded"]==(77 if strict else 108)
        if strict:assert r["cutoff_km"]==75 and r["strict_marginal_max_error"]<1e-8
        else:assert max(r["legacy_max_error"],r["recorded_paired_max_error"])<1e-8
        receipts.append(r)
        s=pd.read_csv(p/"support.csv")
        if sup is None:sup=s
        else:pd.testing.assert_frame_equal(s,sup)
        d=pd.read_csv(p/"tile_transitions.csv.gz")
        assert len(d)==r["n_rows"] and set(d.model)==set(r["models"])
        frames.append(d)
    d=pd.concat(frames,ignore_index=True)
    assert len(receipts)==3 and d.model.nunique()==27 and d.institution.nunique()==16
    assert not d.duplicated(["tile"]+K).any()
    assert d.groupby("tile").size().eq(27*2*3).all()
    for v in ["both","lo_only","hi_only","neither"]:assert d[v].between(0,1).all()
    assert np.allclose(d[["both","lo_only","hi_only","neither"]].sum(1),1,atol=1e-10,rtol=0)
    assert np.allclose(d.both,d.farther+d.nearer+d.tie,atol=1e-10,rtol=0)
    assert np.allclose(d.wide_lo,d.both+d.lo_only,atol=1e-10,rtol=0)
    assert np.allclose(d.wide_hi,d.both+d.hi_only,atol=1e-10,rtol=0)
    return d,receipts
def main(primary,strict,out):
    out.mkdir(exist_ok=True,parents=True)
    p,pr=read(primary,False);s,sr=read(strict,True)
    assert set(p.model)==set(s.model)
    ids=set(s.tile);assert ids.issubset(set(p.tile))
    met=["wide_lo","wide_hi","both","lo_only","hi_only","neither","shift_sum","farther","nearer","tie"]
    parts=[];rows=[]
    for cut,d in [(100,p),(75,s)]:
        for comparison in ("own_support","shared_100_75"):
            x=d if comparison=="own_support" else d[d.tile.isin(ids)]
            for group,z in [("all",x),("recorded",x[x.recorded])]:
                for w in ("tile_equal","block_equal"):
                    b=z.groupby(K,as_index=False)[met].mean() if w=="tile_equal" else z.groupby(K+["block"],as_index=False)[met].mean().groupby(K,as_index=False)[met].mean()
                    b["availability_delta"]=b.wide_hi-b.wide_lo
                    b["conditional_shift_km"]=b.shift_sum/b.both.replace(0,np.nan)
                    b["conditional_farther"]=b.farther/b.both.replace(0,np.nan)
                    b["cutoff"]=cut;b["comparison"]=comparison;b["group"]=group;b["weighting"]=w
                    b["tiles"]=z.tile.nunique();b["blocks"]=z.block.nunique()
                    parts.append(b)
                    for (period,scale),v in b.groupby(["period","multiplier"]):
                        assert len(v)==27
                        row=dict(cutoff=cut,comparison=comparison,group=group,weighting=w,period=period,multiplier=float(scale),tiles=int(v.tiles.iloc[0]),blocks=int(v.blocks.iloc[0]))
                        for m in met+["availability_delta","conditional_shift_km","conditional_farther"]:
                            a=v[m].dropna();row[m]=float(a.mean()) if len(a) else None
                        for m in ["availability_delta","conditional_shift_km"]:
                            a=v.dropna(subset=[m]);i=a.groupby("institution")[m].mean()
                            row[m+"_defined"]=len(a);row[m+"_positive"]=int((a[m]>1e-9).sum());row[m+"_negative"]=int((a[m]<-1e-9).sum())
                            row[m+"_institution_equal"]=float(i.mean()) if len(i) else None
                            row[m+"_loo"]=[float(min(i.drop(k).mean() for k in i.index)),float(max(i.drop(k).mean() for k in i.index))] if len(i)>1 else None
                        rows.append(row)
    b=pd.concat(parts,ignore_index=True)
    b.to_csv(out/"model_mapping_conditional.csv",index=False)
    pd.DataFrame(rows).to_csv(out/"mapping_conditional_summary.csv",index=False)
    # Compare cutoff effects on paired model-level estimands, restricted to
    # shared tile sets; conditional survivors need not be the same vectors.
    diff=[]
    c=b[b.comparison=="shared_100_75"]
    kk=K+["group","weighting"]
    a=c[c.cutoff==100].set_index(kk).sort_index()
    z=c[c.cutoff==75].set_index(kk).sort_index()
    assert a.index.equals(z.index)
    delta=z[["availability_delta","conditional_shift_km","both"]]-a[["availability_delta","conditional_shift_km","both"]]
    for k,v in delta.reset_index().groupby(["period","multiplier","group","weighting"]):
        diff.append(dict(period=k[0],multiplier=float(k[1]),group=k[2],weighting=k[3],**{m:float(v[m].mean()) if v[m].notna().any() else None for m in ["availability_delta","conditional_shift_km","both"]},defined=int(v.conditional_shift_km.notna().sum())))
    rec=dict(status="EXECUTED",primary_receipts=pr,strict_receipts=sr,results=rows,shared_tile_cutoff_differences=diff,limits="Conditional subset and candidate/reference marine support change across mapping cutoffs; identical tiles and model roster only. This is sensitivity, not independent replication.")
    (out/"summary.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("STRICT75_RESULT",json.dumps(dict(results=[r for r in rows if r["period"]=="2081-2100" and r["weighting"]=="tile_equal"],differences=[r for r in diff if r["period"]=="2081-2100"]),allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
