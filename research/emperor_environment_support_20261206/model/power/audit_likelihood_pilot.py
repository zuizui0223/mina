#!/usr/bin/env python3
"""Read the existing *synthetic* JAGS results, without re-fitting them."""
import csv, json, math, sys
from pathlib import Path
from collections import Counter

CASES = ["null_case","temperature_pos","temperature_neg","salinity_pos","salinity_neg","joint","stress"]
TRUTH = {"null_case":[0,0],"temperature_pos":[.1,0],"temperature_neg":[-.1,0],
         "salinity_pos":[0,.1],"salinity_neg":[0,-.1],"joint":[.2,-.2],"stress":[.2,-.2]}
KEYS = {"r_mean_grandmean_mu","r_mean_grandmean_sigma","logX1_mean","logX1_sigma",
        "r_sigma","prob_occ","sigma_year","DoS_slope","aerial_sigma"}
def f(v):
    try:
        n=float(v)
        return n if math.isfinite(n) else None
    except (ValueError,TypeError): return None
def rows(path):
    with path.open(newline="") as fh: return list(csv.DictReader(fh))
def family(p):
    return p.split("[")[0]
def compact(r):
    return {k:(r[k] if k in ("parameter","term") else f(r.get(k))) for k in ("parameter","term","mean","q025","q975","Rhat","ESS","prob_positive","prob_negative") if k in r}
def audit(base, cases):
    out=[]
    for case in cases:
        p=base/("emperor-blind-pilot-"+case)
        stat=json.loads((p/"fit_status.json").read_text())
        status=stat["status"]
        rec={"case":case,"status":status,"truth":TRUTH[case]}
        if case=="stress":
            if status!="SYNTHETIC_INPUT_SUPPORT_HOLD": raise ValueError("stress must remain held")
            out.append(rec)
            continue
        if stat.get("input_status")!="SYNTHETIC_INPUTS_READY" or stat["source_manifest"].get("biological_response_magnitudes_read_by_script") is not False:
            raise ValueError("unexpected non-blind result")
        r=rows(p/"summary.csv")
        coeff=rows(p/"coefficients.csv")
        nonconstant=[v for v in r if v["constant_across_all_chains"].upper()!="TRUE"]
        bad_rhat=[v for v in nonconstant if f(v["Rhat"]) is None or f(v["Rhat"])>1.05]
        keys=[v for v in r if v["parameter"] in KEYS or family(v["parameter"]) in ("beta","sat_slope","sat_CV")]
        bad_ess=[v for v in keys if f(v["ESS"]) is None or f(v["ESS"])<400]
        targets=[compact(v) for v in coeff if v["term"] in ("temperature","salinity")]
        for t in targets:
            true=TRUTH[case][0 if t["term"]=="temperature" else 1]
            t["truth"]=true
            t["contains_truth"]=t["q025"]<=true<=t["q975"]
            t["excludes_zero"]=t["q025"]>0 or t["q975"]<0
        rec.update(adapted=stat.get("adaptation_complete"),finite_draws=stat.get("finite_draws"),
                   max_Rhat=stat.get("maximum_nonconstant_Rhat"),min_key_ESS=stat.get("minimum_key_parameter_ESS"),
                   nonfinite_Rhat_count=sum(f(v["Rhat"]) is None for v in nonconstant),
                   nonfinite_Rhat_nodes=[v["parameter"] for v in nonconstant if f(v["Rhat"]) is None],
                   diagnostic_errors=stat.get("diagnostic_errors",[]),
                   failed_Rhat_families=dict(Counter(family(v["parameter"]) for v in bad_rhat)),
                   failed_Rhat_top=[compact(v) for v in sorted(bad_rhat,key=lambda v:f(v["Rhat"]) or float("inf"),reverse=True)[:12]],
                   failed_ESS=[compact(v) for v in bad_ess],target_coefficients=targets,
                   ppc=[{"group":v["group"],"tail":f(v["posterior_tail_probability"])} for v in rows(p/"ppc.csv")])
        out.append(rec)
    return out
if __name__=="__main__":
    base=Path(sys.argv[1])
    output=Path(sys.argv[2])
    cases=sys.argv[3:] or CASES
    recs=audit(base,cases)
    result={"status":"SYNTHETIC_DIAGNOSTIC_READBACK","source_run":47654864239 if len(cases)==7 else None,
            "empirical_responses_read":False,"cases":recs,
            "warning":"Single replicate per case; nonconverged estimates are diagnostic only; no power or false-positive rate."}
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2)+"\n")
    for r in recs: print("PILOT_DIAGNOSTIC "+json.dumps(r,separators=(",",":")))
