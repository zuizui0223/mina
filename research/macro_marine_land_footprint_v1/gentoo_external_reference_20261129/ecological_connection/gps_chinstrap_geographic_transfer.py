"""Separate stage-mixed breeding-season CHPE geographic test.
Frozen after exact-ID support audit but before new site climate outcomes.
Published BAS GPS v2 metadata establishes breeding population, NOT stage of
unlabelled deployments. Use all exact unique IDs at Laurie/Monroe/Signy/Powell.
Fixed colony coordinates from Phillips et al. (2021) public analysis code,
4. add GPS to dives 210212.R. Return endpoints within 10km of published colony;
no inferred stage, no first-fix anchor, no nearest-wet rescue.
Same ring/month/environment QA and linear primary/quad sensitivity as
gps_niche_transfer. Primary leave-one-site-out (>=5 deployments each, >=3 sites);
separate paired same-season site transfer (>=5/site). Explicit confounding by
site/season/stage; no significance or new biological causal claim.
"""
import sys, json, re, zipfile, hashlib
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
import pandas as pd
import gps_niche_transfer as base
old=base.old
ANCHOR={"Laurie":(-60.683468,-44.589999),"Powell":(-60.72775,-45.02309),"Monroe":(-60.6039,-46.0601),"Signy":(-60.708532,-45.595359)}
def read_chpe(root):
    p=root/"CHPE.zip"
    assert hashlib.sha256(p.read_bytes()).hexdigest()==base.old.EXPECTED["CHPE"][1]
    records=[];audit=defaultdict(Counter);unmatched=Counter();unmatched_samples=defaultdict(list);meta_prefix=Counter()
    with zipfile.ZipFile(p) as z:
        names=[n for n in z.namelist() if n.lower().endswith(".csv")]
        md=[n for n in names if "metadata" in n.lower()];assert len(md)==1
        m=pd.read_csv(z.open(md[0]),encoding="utf-8-sig")
        m["Dep_ID"]=m.Dep_ID.astype(str).str.upper().str.strip()
        iddups=set(m.loc[m.Dep_ID.duplicated(keep=False),"Dep_ID"])
        for k in m.Dep_ID:meta_prefix[re.sub(r"\d.*","",k)]+=1
        m=m[~m.Dep_ID.isin(iddups)].set_index("Dep_ID")
        files=[n for n in names if n not in md]
        tdups=Counter(Path(n).name.split("_")[0].upper() for n in files)
        for n in files:
            dep=Path(n).name.split("_")[0].upper()
            prefix=re.sub(r"\d.*","",dep)
            if tdups[dep]!=1 or dep in iddups or dep not in m.index:
                unmatched[prefix]+=1
                if len(unmatched_samples[prefix])<3:unmatched_samples[prefix].append(Path(n).name)
                continue
            r=m.loc[dep]
            sites=[s for s in ANCHOR if s.lower() in str(r.Location).lower()]
            if len(sites)!=1:audit["unresolved_site"]["n"]+=1;continue
            site=sites[0];c=audit[site];c["unique_track"]+=1
            sk=[k for k in r.index if k.lower().startswith("stage")];assert len(sk)==1
            known=old.norm(r[sk[0]]) in {"guard","incubation","creche","chick guard","brood guard","incubating"}
            c["stage_known" if known else "stage_unknown"]+=1
            start=pd.to_datetime(r.get("Date_deployed"),format="%d/%m/%Y",errors="coerce")
            ek=[k for k in r.index if k.lower().startswith(("date_retrieved","date_retreived"))]
            end=pd.to_datetime(r[ek[0]],format="%d/%m/%Y",errors="coerce") if len(ek)==1 else pd.NaT
            if pd.isna(start) or pd.isna(end) or end<start:c["date_gate"]+=1;continue
            d=pd.read_csv(z.open(n),encoding="utf-8-sig").rename(columns={"DateTime":"t","Latitude_degrees_north":"lat","Longitude_degrees_east":"lon"})
            d["t"]=pd.to_datetime(d.t,errors="coerce",utc=True).dt.tz_convert(None)
            for k in ("lat","lon"):d[k]=pd.to_numeric(d[k],errors="coerce")
            d=old.cleandata(d[(d.t>=start)&(d.t<end+pd.Timedelta(days=1))])
            if len(d)<2:c["empty"]+=1;continue
            yr=old.season(start)
            if any(old.season(t)!=yr for t in d.t):c["season_gate"]+=1;continue
            f,l=d.iloc[0],d.iloc[-1];anchor=ANCHOR[site]
            if max(old.distance(*anchor,[f.lat,l.lat],[f.lon,l.lon]))>10:c["published_anchor_return_gate"]+=1;continue
            d=old.get_hourly(d,anchor,yr)
            if d is None:c["hour_gate"]+=1;continue
            c["eligible"]+=1
            records.append(("BAS_CHPE_STAGE_MIXED","CHPE",site,"mixed",yr,dep,anchor,"published_colony",d))
    result=dict(site_audit={k:dict(v) for k,v in audit.items()},unmatched_track_prefix=dict(unmatched),unmatched_examples=dict(unmatched_samples),metadata_prefix=dict(meta_prefix),total=len(records))
    print("CHPE_STAGE_MIXED_PRE_SUPPORT",json.dumps(result),flush=True)
    return records,result
def validate(choices):
    folds=[];sites=sorted({r["site"] for r in choices});counts={s:base.depcount([x for x in choices if x["site"]==s]) for s in sites}
    eligible=[s for s in sites if counts[s]>=5]
    if len(eligible)>=3:
        for s in eligible:
            train=[r for r in choices if r["site"] in eligible and r["site"]!=s];test=[r for r in choices if r["site"]==s]
            folds.append(dict(panel="CHPE_geographic_stage_mixed",held=s,train_n=base.depcount(train),test_n=base.depcount(test),linear=base.fit_eval(train,test,False),quadratic=base.fit_eval(train,test,True)))
    ys=sorted({r["season"] for r in choices})
    pair_support=[]
    for y in ys:
        by={s:[r for r in choices if r["site"]==s and r["season"]==y] for s in sites}
        by={s:r for s,r in by.items() if base.depcount(r)>=5}
        pair_support.append(dict(season=y,eligible_sites={s:base.depcount(r) for s,r in by.items()}))
        for s,test in by.items():
            for t,train in by.items():
                if s==t:continue
                folds.append(dict(panel="CHPE_same_season_stage_mixed",held=s,train_site=t,season=y,train_n=base.depcount(train),test_n=base.depcount(test),linear=base.fit_eval(train,test,False),quadratic=base.fit_eval(train,test,True)))
    geo=[x for x in folds if x["panel"]=="CHPE_geographic_stage_mixed"]
    gate=len(geo)>=3 and all(x["linear"]["gain_nats_per_fix"]>0 and x["linear"]["test_used_in_train_marginal_envelope"]>=.8 for x in geo)
    return dict(status="EXECUTED",site_counts=counts,eligible_sites=eligible,pair_support=pair_support,folds=folds,geographic_primary_gate=gate,limits="Stage-mixed breeding sample; exact source IDs; published fixed colony anchors; held site and season confounded. Same-season paired tests remove year but not stage differences. No stage-known geographic inference or future projection.")
if __name__=="__main__":
    # Reuse exact existing environment extraction, choice-set creation, weighting
    # and validation functions; replace only source support and split logic.
    old.read_bas=read_chpe
    old.read_raatd=lambda root:([],{"status":"not_in_CHPE_panel"})
    base.validate=validate
    base.main()
