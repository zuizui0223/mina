"""Hinke published raw Argos: structure-only deployment support audit.
No radial Q90 or ecological associations computed. Source checksum frozen.
Primary comparison is January and February separately, first observed position
in Nov-Feb, only first summer season of each deployment; no stage inference.
Publication documents summer breeding deployments but individual stage absent.
Quality classes 1/2/3 primary; class 0 sensitivity; A/B/Z excluded.
One earliest valid fix per recorded clock hour. Require >=12 hourly fixes
between documented colony-proximate positions (within 10 km), >=5 distinct
deployment-months per site/species/month/year and >=5 years; no eight-year
holdout claim. Returning-window condition is a selection limitation, not
proof of individual breeding status or complete trips. No raw locations export.
"""
import io,json,hashlib,zipfile
from collections import Counter
from pathlib import Path
import numpy as np,pandas as pd
from pyproj import Geod
import hinke_public_telemetry_audit as source
# Supplement README has CS 61.4624 S, contradicting original paper Methods
# (62.46 S, 60.79 W) and independent colony coordinates (62.46 S, 60.789 W,
# DOI 10.1111/2041-210X.13015). Freeze the published paper coordinates;
# this is an externally verified metadata correction before response readout.
# COPA remains exactly as supplied in the supplement.
ANCHORS={"CS":(-62.46,-60.79),"COPA":(-62.2137,-58.4206)}
SHA="84d83d6782c3e7763e26daad2adc9c92c226efbe82c2b3eb2ac53d92a9628547"
TRACK_SHA="40e7621522ee32eb061a760047b32f20d7405a743bdfa655063368966e9947e9"
G=Geod(ellps="WGS84")
def ingest():
    b,rec=source.get();assert rec["sha256"]==SHA,"archive digest changed"
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        raw=z.read("Data/satellite telemetry.csv")
        assert hashlib.sha256(raw).hexdigest()==TRACK_SHA
        d=pd.read_csv(io.BytesIO(raw),dtype=str,keep_default_na=False)
    assert len(d)==108103
    cols=["Deployment","Type","Latitude","Longitude","Loc.Qual","Date","Time","Spp","Site"]
    assert all(k in d for k in cols)
    d=d[cols].copy()
    for c in ("Deployment","Type","Loc.Qual","Spp","Site"):d[c]=d[c].str.strip().str.upper()
    print("HINKE_RAW_METADATA",json.dumps({"type":d.Type.value_counts().to_dict(),"quality":d["Loc.Qual"].value_counts().to_dict(),"n_deployment_ids":int(d.Deployment.nunique())},default=int),flush=True)
    d=d[d.Spp.isin(["ADPE","CHPE","GEPE"])&d.Site.isin(ANCHORS)].copy()
    # Source documentation specifies M/D/Y. Explicit parse, not inference.
    a=d.Date.str.strip()+" "+d.Time.str.strip()
    t=pd.to_datetime(a,format="%m/%d/%Y %H:%M:%S",errors="coerce")
    t=t.fillna(pd.to_datetime(a,format="%m/%d/%y %H:%M:%S",errors="coerce"))
    d["t"]=t
    d["lat"]=pd.to_numeric(d.Latitude,errors="coerce")
    d["lon"]=pd.to_numeric(d.Longitude,errors="coerce")
    raw_support=[]
    for (site,sp,typ),z in d.groupby(["Site","Spp","Type"]):
        raw_support.append(dict(site=site,species=sp,device=typ,rows=len(z),deployments=int(z.Deployment.nunique()),date_parse_n=int(z.t.notna().sum())))
    return d,raw_support,{"request":rec["request"],"bytes":rec["bytes"],"sha256":rec["sha256"]}
def summarize(d,classes):
    rejects=Counter(); rows=[]; raw=[]
    for dep,z in d.groupby("Deployment",sort=True):
        if not dep or z.Site.nunique()!=1 or z.Spp.nunique()!=1 or z.Type.nunique()!=1:
            rejects["ambiguous_id"]+=1;continue
        site,sp,typ=z.Site.iloc[0],z.Spp.iloc[0],z.Type.iloc[0]
        if "ARGOS" not in typ and "PTT" not in typ:
            rejects["not_argos"]+=1;continue
        if z.t.isna().any():
            rejects["unparsed_timestamp"]+=1;continue
        z=z.sort_values("t"); first=z.t.iloc[0]
        if first.month not in (11,12,1,2):
            rejects["not_first_summer"]+=1;continue
        season=int(first.year-(first.month<7))
        z=z[(z.t.dt.year-(z.t.dt.month<7).astype(int)==season)&z.t.dt.month.isin([11,12,1,2])]
        z=z[z["Loc.Qual"].isin(classes)&z.lat.between(-90,-50,inclusive="left")&z.lon.between(-180,180)]
        z=z.drop_duplicates(["t","lat","lon"])
        z=z[~z.t.duplicated(keep=False)].copy()
        if len(z)<12:rejects["few_valid_fixes"]+=1;continue
        lat,lon=ANCHORS[site]
        a=z.lat.to_numpy();b=z.lon.to_numpy()
        dt=z.t.diff().dt.total_seconds().to_numpy()[1:]
        speed=G.inv(b[:-1],a[:-1],b[1:],a[1:])[2]/dt
        bad=np.r_[False,(speed[:-1]>10)&(speed[1:]>10),False]
        z=z.loc[~bad].copy()
        z["r"]=G.inv(np.full(len(z),lon),np.full(len(z),lat),z.lon.to_numpy(),z.lat.to_numpy())[2]/1000
        near=np.flatnonzero(z.r.to_numpy()<=10)
        if len(near)<2:rejects["no_two_colony_fixes"]+=1;continue
        z=z.iloc[near[0]:near[-1]+1].copy()
        z["hour"]=z.t.dt.floor("h")
        z=z.drop_duplicates("hour",keep="first")
        z=z[z.r>2]
        for m,zz in z.groupby(z.t.dt.month):
            if int(m) not in (1,2):continue
            if len(zz)<12:continue
            year=int(zz.t.dt.year.iloc[0])
            raw.append(dict(site=site,species=sp,month=int(m),year=year))
    count=Counter((x["site"],x["species"],x["month"],x["year"]) for x in raw)
    for (site,sp,m,y),n in sorted(count.items()):
        rows.append(dict(site=site,species=sp,month=m,year=y,n_deployment_months=n))
    panels=[]
    for site,sp,m in sorted(set((x["site"],x["species"],x["month"]) for x in rows)):
        ys=[x["year"] for x in rows if (x["site"],x["species"],x["month"])==(site,sp,m) and x["n_deployment_months"]>=5]
        panels.append(dict(site=site,species=sp,month=m,years=ys,n_years=len(ys),exploratory_gate=len(ys)>=5))
    return dict(quality_classes=classes,rejections=dict(rejects),monthly_support=rows,panels=panels)
def main():
    out=Path("out_hinke_support");out.mkdir(exist_ok=True)
    d,raw,receipt=ingest()
    result=dict(receipt=receipt,anchors=ANCHORS,coordinate_correction="CS original article Methods DOI 10.1371/journal.pone.0170132; README latitude typo; original support run 47199403742 invalid for CS",raw_support=raw,primary=summarize(d,["1","2","3"]),class0_sensitivity=summarize(d,["0","1","2","3"]),
        limits="Returning summer Argos records, stage unknown; no radial outcomes. No equivalence with GPS or breeding-phase labels. Counts are deployments, not verified unique individuals. Source observations Jan/Feb; krill survey only 2009-2011; no prey mediation.")
    (out/"hinke_deployment_support.json").write_text(json.dumps(result,indent=2,default=int))
    print("HINKE_DEPLOYMENT_SUPPORT",json.dumps(result,default=int),flush=True)
if __name__=="__main__":main()
