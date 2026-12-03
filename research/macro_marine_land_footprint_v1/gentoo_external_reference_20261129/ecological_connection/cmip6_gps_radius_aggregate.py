"""Aggregate empirical-radius GPS-conditioned climate accessibility.
Frozen before 27-model tracked-location outcomes. Keep all groups and scales;
do not choose radius, stage or threshold from outcome. Compare matched
ring-control only when all tracked monthly profiles had eligible controls.
Model/institution weighting and leave-institution sensitivity are descriptive.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
G=["source","species","site","stage"]
KEY=G+["reference","scenario","period","threshold"]
R=["q90","q90_plus25","q90_plus50","max","100","300","union"]
MET=[a+"_"+b for a in ("baseline","later","loss") for b in R]+["n_unique_native","native_mapping_km","q90"]
def main(shards,roster,out):
    out.mkdir(exist_ok=True,parents=True)
    wanted=set(json.loads((roster/"roster.json").read_text())["sets"]["expanded"])
    pieces=[];models=[];support=None;receipts=[]
    for p in sorted(shards.iterdir()):
        rec=json.loads((p/"receipt.json").read_text())
        assert rec["status"]=="EXECUTED" and len(rec["models"])==9
        receipts.append(rec);models+=rec["models"]
        if support is None:support=rec["groups"]
        else:assert support==rec["groups"]
        d=pd.read_csv(p/"model_gps_accessibility.csv",dtype={"threshold":str})
        assert len(d)==rec["n_group_rows"] and set(d.model)==set(rec["models"])
        pieces.append(d)
    assert len(receipts)==3 and len(models)==len(set(models))==27 and set(models)==wanted
    d=pd.concat(pieces,ignore_index=True)
    assert not d.duplicated(KEY+["model"]).any()
    assert d.groupby(KEY).model.nunique().eq(27).all() and d.groupby(KEY).institution.nunique().eq(16).all()
    assert np.allclose(d.baseline_union,1,atol=1e-10)
    for r in R:assert np.allclose(d["baseline_"+r]-d["later_"+r],d["loss_"+r],atol=1e-10)
    s={tuple(r[k] for k in G):r for r in support}
    rows=[];contrasts=[];controls=[]
    for k,g in d.groupby(KEY):
        m=g[MET].mean();i=g.groupby("institution")[MET].mean().mean()
        sup=s[k[:4]]
        rows.append(dict(zip(KEY,k))|dict(models=27,institutions=16,support_screen=sup["support_screen"],matched_deps=sup["matched_deps"],matched_months=sup["matched_months"],matched_years=sup["matched_years"],model_equal=m.to_dict(),institution_equal=i.to_dict()))
    for k,g in d[d.scenario.isin(["ssp245","ssp585"])].groupby(G+["reference","period","threshold"]):
        lo=g[g.scenario=="ssp245"].set_index("model");hi=g[g.scenario=="ssp585"].set_index("model").reindex(lo.index)
        assert set(lo.index)==set(hi.index)==wanted and hi.institution.eq(lo.institution).all()
        delta=hi[MET]-lo[MET];inst=delta.assign(institution=lo.institution).groupby("institution").mean()
        losscols=["loss_"+r for r in R]
        sup=s[k[:4]]
        contrasts.append(dict(zip(G+["reference","period","threshold"],k))|dict(support_screen=sup["support_screen"],model_equal=delta[losscols].mean().to_dict(),institution_equal=inst[losscols].mean().to_dict(),positive_models={v:int((delta[v]>1e-12).sum()) for v in losscols},leave_institution_delta={v:[float(min(inst[v].drop(i).mean() for i in inst.index)),float(max(inst[v].drop(i).mean() for i in inst.index))] for v in losscols}))
    for k,g in d.groupby(G+["scenario","period","threshold"]):
        sup=s[k[:4]]
        if sup["ring_control_months"]!=sup["matched_months"]:continue
        if set(g.reference)!={"tracked","ring_available"}:continue
        a=g[g.reference=="tracked"].set_index("model");b=g[g.reference=="ring_available"].set_index("model").reindex(a.index)
        assert len(a)==27 and set(a.index)==wanted and a.institution.eq(b.institution).all()
        delta=a[MET]-b[MET]
        losscols=["loss_"+r for r in R]
        controls.append(dict(zip(G+["scenario","period","threshold"],k))|dict(support_screen=sup["support_screen"],matched_months=sup["matched_months"],tracked_minus_ring_loss=delta[losscols].mean().to_dict(),positive_models={v:int((delta[v]>1e-12).sum()) for v in losscols}))
    d.to_csv(out/"all_model_gps_accessibility.csv",index=False)
    result=dict(status="EXECUTED",models=27,groups=support,summary=rows,contrasts=contrasts,ring_controls=controls,limits="Model-relative climatology at tracking positions, not observed niche or physiological movement limits. Equal months/deployments/seasons. Ring control compared only on identical monthly support; not an independent ecological test.")
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    slim=[]
    for a in rows:
        if a["reference"]=="tracked" and a["support_screen"] and a["threshold"] in ("1.0","historical_Q95") and a["period"] in ("2005-2014","2081-2100"):
            m=a["model_equal"]
            slim.append({k:v for k,v in a.items() if k not in ("model_equal","institution_equal")}|{"model_equal":{k:v for k,v in m.items() if k in ["baseline_q90","later_q90","later_q90_plus25","later_q90_plus50","later_100","later_300","later_union","loss_q90","q90","native_mapping_km","n_unique_native"]}})
    print("GPS_RADIUS_RESULT",json.dumps(dict(groups=support,summary=slim,contrasts=[a for a in contrasts if a["reference"]=="tracked" and a["support_screen"] and a["period"]=="2081-2100"],ring_controls=[a for a in controls if a["support_screen"] and a["period"]=="2081-2100" and a["threshold"] in ("1.0","historical_Q95")]),allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
