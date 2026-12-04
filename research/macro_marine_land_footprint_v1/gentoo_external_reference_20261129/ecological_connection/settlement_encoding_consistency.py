"""Date/identifier consistency audit only, no exposure associations.
Published species mean calendar dates give an external sanity check on the
undocumented encoding, not exact proof of the epoch or day indexing. Candidate
epochs July 1/August 1/September 1, both zero/one-based, compared without any
climate predictor. Do not choose a date origin by regression fit. Quantify
stable repeated source-label and tile/species pairs without treating labels
as confirmed physical cameras or independent colonies.
"""
import io,json,sys
from pathlib import Path
from collections import Counter
import numpy as np,pandas as pd
from settlement_zenodo_source_audit import fetch
from settlement_geographic_support import URL,PIN
from settlement_antecedent_physical_support import get_geometry
PUBLISHED={"Adelie":(10,15),"Chinstrap":(10,29),"Gentoo":(11,1)}
def main(frame,out):
    out.mkdir(exist_ok=True,parents=True)
    raw,r=fetch(URL);assert r["sha256"]==PIN
    d=pd.read_csv(io.BytesIO(raw))
    d["year"]=d.season.str.extract(r"^s(\d{2})-\d{2}$")[0].astype(int)+2000
    d["settlement"]=pd.to_numeric(d.settlement,errors="raise")
    assert len(d)==288 and d.settlement.notna().all() and (d.settlement%1==0).all()
    # Explicit source region indicators are different. Compare both, as well as
    # the prechosen Antarctic latitude rule; never select by biological outcomes.
    cohorts={"latitude_core":d[d.lat<=-60],"front_peninsula":d[d.front=="Peninsula"],"model_peninsula":d[d.model=="Peninsula"]}
    summary={}
    for name,z in cohorts.items():
        by=z.groupby("species").settlement.agg(["size","mean","std","min","max"]).to_dict("index")
        sanity=[]
        for month in (7,8,9):
            for index in (0,1):
                origin=pd.to_datetime(dict(year=z.year,month=month,day=1))
                dates=origin+pd.to_timedelta(z.settlement-index,unit="D")
                off=[]
                for sp,(m,day) in PUBLISHED.items():
                    a=z.species==sp
                    pub=pd.to_datetime(dict(year=z.year[a],month=m,day=day))
                    off.append(float((dates[a]-pub).dt.days.mean()))
                sanity.append(dict(origin_month=month,day_index=index,mean_offsets_days=dict(zip(PUBLISHED,off)),all_dates_after_august=bool((dates>=pd.to_datetime(dict(year=z.year,month=9,day=1))).all()),
                    dates_before_september=int((dates<pd.to_datetime(dict(year=z.year,month=9,day=1))).sum())))
        summary[name]=dict(n=len(z),encoded_day_stats=by,calendar_sanity_checks=sanity)
    geo,rr=get_geometry(frame)
    core=d[d.lat<=-60].copy()
    keys=["colname","cam","species","year"]
    assert not core.duplicated(keys).any() and not geo.duplicated(keys).any()
    core=core.merge(geo[keys+["tile","block"]],on=keys,validate="one_to_one")
    assert len(core)==261
    stable=[];pairs=[]
    for (label,sp),z in core.groupby(["colname","species"]):
        if z.tile.nunique()!=1 or z.cam.nunique()!=1 or z.duplicated("year").any():continue
        if len(z)>=3:stable.append(z)
        y=sorted(map(int,z.year))
        for a,b in zip(y[:-1],y[1:]):
            if b-a!=1:continue
            pairs.append(dict(tile=int(z.tile.iloc[0]),block=str(z.block.iloc[0]),species=sp,year0=a,year1=b,source_label=str(label)))
    assert pairs
    stable=pd.concat(stable,ignore_index=True)
    pairs=pd.DataFrame(pairs)
    u=pairs.drop_duplicates(["tile","species","year0","year1"])
    panel=core.drop_duplicates(["tile","species","year"])
    hist=panel.groupby(["tile","species"]).year.nunique()
    rep=panel.set_index(["tile","species"]).loc[hist[hist>=3].index].reset_index()
    result=dict(status="ENCODING_AND_IDENTIFIER_AUDIT_ONLY",source=r,cohorts=summary,
        label_consistency=dict(stable_repeated_rows=len(stable),stable_label_species_histories=stable.groupby(["colname","species"]).ngroups,
        stable_blocks=int(stable.block.nunique()),tile_species_year_rows=len(panel),tile_species_repeated_year_rows=len(rep),tile_species_histories=int((hist>=3).sum()),tile_species_repeated_blocks=int(rep.block.nunique()),
        consecutive_label_pairs=len(pairs),unique_tile_species_consecutive_pairs=len(u),consecutive_pair_blocks=int(u.block.nunique()),
        pairs_by_block={str(k):int(v) for k,v in u.groupby("block").size().items()}),
        limits="Comparing encoded response days to published rounded dates is a plausibility check, not explicit date-epoch documentation. No climate-outcome regression. Stable source label not a confirmed camera; tile/species aggregation avoids colony count inflation.")
    (out/"encoding_audit.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    print("SETTLEMENT_ENCODING_AUDIT",json.dumps(result,ensure_ascii=True,allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:3]))
