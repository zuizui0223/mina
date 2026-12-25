"""Recompute the published physical headline estimates from model-level summaries.
No climate extraction, site-level input, re-fitting, or biological validation.
"""
import sys,csv,json,math
from pathlib import Path
def read(p):
    with p.open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))
def mean(r,k):
    v=[float(x[k]) for x in r if x.get(k) not in ("",None)]
    assert v and all(math.isfinite(x) for x in v),k
    return math.fsum(v)/len(v)
def select(rows,**kw):
    z=[r for r in rows if all(str(r.get(k))==str(v) for k,v in kw.items())]
    assert len(z)==27,(kw,len(z))
    assert len({r["model"] for r in z})==27 and len({r["institution"] for r in z})==16
    return z
def near(x,y,tol=1e-6):
    assert abs(x-y)<tol,(x,y)
def headline(z,shift):
    for r in z:
        near(sum(float(r[k]) for k in ("both","lo_only","hi_only","neither")),1,1e-8)
        near(float(r["wide_lo"]),float(r["both"])+float(r["lo_only"]),1e-8)
        near(float(r["wide_hi"]),float(r["both"])+float(r["hi_only"]),1e-8)
        if float(r["both"])>0:near(float(r[shift]),float(r["shift_sum"])/float(r["both"]),1e-8)
    return dict(moderate_pct=100*mean(z,"wide_lo"),high_pct=100*mean(z,"wide_hi"),
                difference_pp=100*(mean(z,"wide_hi")-mean(z,"wide_lo")),
                joint_match_pct=100*mean(z,"both"),conditional_shift_km=mean(z,shift),
                positive_models=sum(float(r[shift])>0 for r in z if r.get(shift) not in ("",None)))
def main(full,strict,readback,out):
    out.mkdir(parents=True,exist_ok=True)
    f=read(full/"model_transitions.csv")
    s=read(strict/"model_mapping_conditional.csv")
    # Cast labels serialized by pandas; normalize scale and integer cutoff.
    for r in f+s:
        r["multiplier"]=float(r["multiplier"])
        if "cutoff" in r:r["cutoff"]=int(float(r["cutoff"]))
    base=dict(period="2081-2100",multiplier=1.0,weighting="tile_equal")
    checks={}
    for group,expected in [("all",(57.2068864057,35.4085574368,163.9464787813,27,1346)),("recorded",(66.6933593847,46.0568627664,187.2745731419,26,108))]:
        z=select(f,group=group,**base)
        assert set(int(r["tiles"]) for r in z)=={expected[4]}
        h=headline(z,"cond_shift_sum")
        for k,v in zip(("moderate_pct","high_pct","conditional_shift_km"),expected):near(h[k],v)
        assert h["positive_models"]==expected[3]
        checks[group]=h
    for group,expected in [("all",(169.2332071465,170.6032947829,1124)),("recorded",(220.4231389015,221.2496368451,77))]:
        outrows=[]
        for cutoff,ex in zip((100,75),expected):
            z=select(s,cutoff=cutoff,comparison="shared_100_75",group=group,**base)
            assert set(int(r["tiles"]) for r in z)=={expected[2]}
            h=headline(z,"conditional_shift_km")
            near(h["conditional_shift_km"],ex)
            assert h["positive_models"]==27
            outrows.append(dict(cutoff=cutoff,**h))
        checks["shared_"+group]=outrows
    b=json.loads((readback/"final_readback.json").read_text())
    assert b["tiles"]==1346 and b["recorded"]==108 and b["blocks"]==55 and b["availability_negative_blocks"]==55 and b["conditional_positive_blocks"]==55 and b["marginal_replay_max_error"]==0
    report=dict(status="AGGREGATE_REPLAY_PASS",checks=checks,all_coast_block_readback={k:b[k] for k in ("blocks","availability_negative_blocks","conditional_positive_blocks","defined_model_range","marginal_replay_max_error")},scope="Recomputed headline means and conditional ratios from model-level aggregates; block counts checked against verified receipt. Not raw-field or biological replay; not independent ensemble validation.")
    (out/"aggregate_replay_receipt.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("AGGREGATE_REPLAY_QA",json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:5]))
