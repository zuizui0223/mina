"""Resolve actual Penguin Watch seasonal/coordinate support from the verified Dryad version.
Read no nest contents; only metadata fields and original README documentation."""
import argparse, hashlib, io, json, re, sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Transformer
from audit_reproductive_sources import get, archive, WINDOW

URL="https://datadryad.org/api/v2/versions/69936/download"
FRAME_PIN="13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060"
def main():
    p=argparse.ArgumentParser();p.add_argument("frame_zip",type=Path);p.add_argument("out",type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    raw,receipt=get(URL);assert raw is not None
    members=dict(archive(raw))
    assert {"README.txt","data_files.zip"}<=set(members)
    readme=members["README.txt"].decode("utf-8",errors="replace")
    # Report only documentation lines mentioning site/season/coordinate definitions.
    lines=[line for line in readme.splitlines() if re.search(r"season_year|col_lat|col_lon|camera_letter|view_letter|site:",line,re.I)]
    print("README_DEFINITIONS",json.dumps(lines))
    inner=dict(archive(members["data_files.zip"]))
    name=next(n for n in inner if n=="PW_data_2019-10-07.csv")
    cols=["site","camera_letter","view_letter","season_year","imageid","col_lat","col_lon","datetime","year","month","day"]
    d=pd.read_csv(io.BytesIO(inner[name]),usecols=cols,dtype={"site":str,"season_year":str})
    assert len(d)==20071
    print("SEASON_LABELS",json.dumps(sorted(d.season_year.dropna().unique().tolist())))
    # Resolve Southern Hemisphere season using actual capture date. Compare the
    # original season label to date-derived start year; never use year alone.
    dt=pd.to_datetime(d.datetime,format="mixed",errors="coerce")
    dy=pd.to_numeric(d.year,errors="coerce");dm=pd.to_numeric(d.month,errors="coerce")
    valid=dy.notna()&dm.between(1,12)
    assert valid.all()
    d["date_season"]=(dy-(dm<7).astype(int)).astype(int)
    # Publisher README explicitly defines season_year as END year (2015/16=2016).
    # Do not replace it with a conflicting camera calendar date.
    declared=pd.to_numeric(d.season_year,errors="raise").astype(int)-1
    capture_mismatch=dt.notna()&(d.date_season!=(dt.dt.year-(dt.dt.month<7).astype(int)))
    declared_mismatch=d.date_season!=declared
    d["calendar_conflict"]=capture_mismatch|declared_mismatch|dt.isna()
    print("CALENDAR_QA",json.dumps({"timestamp_vs_columns":int(capture_mismatch.sum()),"declared_vs_calendar":int(declared_mismatch.sum()),"timestamp_missing":int(dt.isna().sum())}))
    crosstab=d.groupby(["season_year","date_season"],dropna=False).size().reset_index(name="rows")
    print("SEASON_CROSSWALK",crosstab.to_json(orient="records"))
    d["date_season"]=declared
    # Use date-confirmed season start. Source label may use ending year or
    # another convention; flag any inconsistent mapping, do not pool blindly.
    d["lat"]=pd.to_numeric(d.col_lat,errors="coerce");d["lon"]=pd.to_numeric(d.col_lon,errors="coerce")
    assert d[["lat","lon"]].notna().all().all() and d.lat.between(-90,90).all() and d.lon.between(-180,180).all()
    frame_raw=a.frame_zip.read_bytes();assert hashlib.sha256(frame_raw).hexdigest()==FRAME_PIN
    with zipfile.ZipFile(io.BytesIO(frame_raw)) as z:
        f=pd.read_csv(z.open("opportunity_tiles.csv")).query("band_km==5")
    assert len(f)==1722 and f.tile.is_unique
    tr=Transformer.from_crs(4326,3031,always_xy=True)
    x,y=tr.transform(d.lon.to_numpy(),d.lat.to_numpy())
    col=np.floor((np.asarray(x)+3500000)/10000).astype(int);row=np.floor((3500000-np.asarray(y))/10000).astype(int)
    d["tile"]=np.where((col>=0)&(col<700)&(row>=0)&(row<700),700*row+col,-1)
    d=d.merge(f[["tile","block"]],on="tile",how="left",validate="many_to_one")
    d["antarctic"]=d.lat<=-60
    d["overlap"]=d.date_season.isin(WINDOW)
    rows=[]
    for (site,season),g in d.groupby(["site","date_season"]):
        rows.append({"site":site,"season_start":int(season),"rows":len(g),"original_season_labels":sorted(g.season_year.unique().tolist()),"lat_min":float(g.lat.min()),"lat_max":float(g.lat.max()),"lon_min":float(g.lon.min()),"lon_max":float(g.lon.max()),"camera_views":int(g[["camera_letter","view_letter"]].drop_duplicates().shape[0]),"calendar_conflict_rows":int(g.calendar_conflict.sum()),"date_min":str(g.datetime.min()),"date_max":str(g.datetime.max()),"tiles":sorted(int(t) for t in g.tile.unique()),"blocks":sorted(str(t) for t in g.block.dropna().unique()),"all_antarctic":bool(g.antarctic.all()),"year_candidate":bool(g.overlap.all()),"all_on_coastal_frame":bool(g.block.notna().all())})
    support=pd.DataFrame(rows)
    usable=support.query("all_antarctic and year_candidate and all_on_coastal_frame").copy()
    reps=usable.groupby("site").season_start.nunique()
    repeated=usable[usable.site.isin(reps[reps>=2].index)]
    blocks=sorted({b for bb in repeated.blocks for b in bb})
    clean=usable.query("calendar_conflict_rows==0")
    clean_counts=clean.groupby("site").season_start.nunique()
    clean_reps=clean[clean.site.isin(clean_counts[clean_counts>=2].index)]
    clean_blocks=sorted({b for bb in clean_reps.blocks for b in bb})
    result={"status":"GEOGRAPHIC_SUPPORT_ONLY","effects_computed":False,"source":receipt,"source_member_sha256":hashlib.sha256(inner[name]).hexdigest(),"all_site_seasons":len(support),"all_sites":support.site.nunique(),"antarctic_year_frame_candidates":len(usable),"candidate_sites":usable.site.nunique(),"repeat_candidate_site_years":len(repeated),"repeat_candidate_sites":repeated.site.nunique(),"repeat_candidate_blocks":blocks,"repeat_candidate_block_n":len(blocks),"minimum_five_block_gate":len(blocks)>=5,"strict_calendar_clean_repeat_sites":int(clean_reps.site.nunique()),"strict_calendar_clean_repeat_site_years":len(clean_reps),"strict_calendar_clean_repeat_blocks":clean_blocks,"limits":"Upper bound on support only: exact physical year/month values, stage completeness, observation denominators, and NOAA camera overlap not yet checked."}
    print("SUPPORT_RESULT",json.dumps(result))
    print("SITE_SEASONS",json.dumps(rows))
    (a.out/"result.json").write_text(json.dumps(result,indent=2));support.to_json(a.out/"site_seasons.json",orient="records",indent=2)
if __name__=="__main__":main()
