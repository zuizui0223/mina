"""Metadata support only: original acoustic geometry and dates of fledging weights."""
import hashlib,io,json,re,sys,zipfile
from pathlib import Path
import pandas as pd
import numpy as np
from pyproj import Transformer
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
p=Path(sys.argv[1])
assert hashlib.sha256(p.read_bytes()).hexdigest()=="9537a2e1a390f05302acd915dfb0058df65df94e1347c802113bfa930faf0f53"
pins={"wcb/cruises_data.csv":"56e337c5f75b46cd9fdbc993224f1a08c19665eb408943920b39a05d3b827518",
"wcb/density_data.csv":"40f62988dceca57b5ee5825ef45a9fd4c0abe7dc1c12306a9dfd29f4786ba015",
"wcb/readme_fields.csv":"3e4d163b10cefa50f0762f53659788d8bd9644e47ffc39222e99faf7e71892ff",
"macaroni_mass/bi_mac_fledging_weight.csv":"e2c86d07e1132005ef77dd47c5bf4590e80d722ea9acc44b30292c9c9446e6be",
"gentoo_mass/gentoo_fledging_weights_2025.csv":"0540414b1962532c86a8a432397bc4169e95354764449605c864db19cca6e684"}
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    data={}
    for k,v in pins.items():
        b=z.read(k);assert hashlib.sha256(b).hexdigest()==v;data[k]=b
def log(k,d):print(k+" "+json.dumps(d,ensure_ascii=False,separators=(",",":"),allow_nan=False),flush=True)
def n(s):return pd.to_numeric(s,errors="coerce")
def date_string(s):return s.strftime("%Y-%m-%d") if pd.notna(s) else None
a=pd.read_csv(io.BytesIO(data["wcb/density_data.csv"]))
assert len(a)==26593
names=list(a.columns)
t=pd.to_datetime(pd.DataFrame({k:n(a["GMT "+k.capitalize()]) for k in ["year","month","day","hour","minute","second"]}),errors="coerce",utc=True)
lat=n(a["Latitude (decimal degrees)"]);lon=n(a["Longitude (decimal degrees)"]);ds=n(a["Distance (m)"]);den=n(a["Density (g m^-2)"])
# Date window is original study's Dec 1 through Feb 16.
timeok=t.notna()&((t.dt.month==12)|(t.dt.month==1)|((t.dt.month==2)&(t.dt.day<=16)))
season=t.dt.year+(t.dt.month==12).astype(int)
geo=lat.between(-54.061,-53.143)&lon.between(-39.607,-37.591)
# Published source uses recorded positive integration length <=1000m.
valid=timeok&season.between(1997,2020)&geo&np.isfinite(ds)&(ds>0)&(ds<=1000)&np.isfinite(den)&(den>=0)&a.Cruise.notna()
q=pd.DataFrame({"season":season[valid].astype(int),"cruise":a.Cruise[valid].astype(str),"t":t[valid],"lat":lat[valid],"lon":lon[valid],"ds":ds[valid]})
T=Transformer.from_crs("EPSG:4326","EPSG:3031",always_xy=True)
x,y=T.transform(q.lon.to_numpy(),q.lat.to_numpy())
q["cell"]=[str(int(a))+":"+str(int(b)) for a,b in zip(np.floor(x/10000),np.floor(y/10000))]
# Geometric metadata only. No density summaries; no claim of same transects.
cruises=[]
for (year,cruise),g in q.groupby(["season","cruise"]):
    cruises.append({"season":int(year),"cruise":str(cruise),"valid_intervals":len(g),"first_date":date_string(g.t.min()),"last_date":date_string(g.t.max()),"length_km":float(g.ds.sum()/1000),"cells10km":int(g.cell.nunique())})
yearsets={int(k):set(g.cell) for k,g in q.groupby("season")}
common=set.intersection(*yearsets.values()) if yearsets else set()
a_meta={"rows":len(a),"headers":names,"time_valid":int(t.notna().sum()),"calendar_window_valid":int(timeok.sum()),"coordinate_valid":int(geo.sum()),"distance_valid":int((np.isfinite(ds)&(ds>0)&(ds<=1000)).sum()),"density_finite_nonnegative":int((np.isfinite(den)&(den>=0)).sum()),"admitted_rows":len(q),"duplicate_record_extra":int(a.Record.duplicated().sum()),"seasons":sorted(yearsets),"n_cruises":int(q.cruise.nunique()),"cruises":cruises,"common_10km_cells_all_seasons":len(common),"union_10km_cells":len(set.union(*yearsets.values())) if yearsets else 0,"exact_transect_id_present":False,"bottom_depth_present":False}


meta={}
for sp,k,fmt,minimum in [("macaroni","macaroni_mass/bi_mac_fledging_weight.csv","%d-%b-%y",100),("gentoo","gentoo_mass/gentoo_fledging_weights_2025.csv","%d/%m/%Y",40)]:
    d=pd.read_csv(io.BytesIO(data[k]),comment="#",dtype=str,skip_blank_lines=True)
    d.columns=[c.lower() for c in d.columns]
    assert list(d.columns)==["species","date","weight_kg"]
    dt=pd.to_datetime(d.date,format=fmt,errors="coerce")
    mass=n(d.weight_kg)
    ok=dt.notna()&dt.dt.year.between(1989,2025)&dt.dt.month.isin([1,2,3])&np.isfinite(mass)&(mass>0)
    e=pd.DataFrame({"date":dt[ok],"year":dt[ok].dt.year.astype(int)})
    m={}
    for year,g in e.groupby("year"):
        m[int(year)]={"n":len(g),"first":date_string(g.date.min()),"last":date_string(g.date.max()),"distinct_days":int(g.date.nunique())}
    meta[sp]={"rows":len(d),"date_parse_valid":int(dt.notna().sum()),"numeric_and_date_valid":int(ok.sum()),"source_minimum":minimum,"source_species_labels":{str(k):int(v) for k,v in d.species.value_counts().items()},"years":m}
# Only date and count metadata are used below.
results=[]
for cr in cruises:
    y=cr["season"];z={"season":y,"cruise":cr["cruise"],"last_acoustic":cr["last_date"]}
    flags=[];sample=[]
    for sp,p in meta.items():
        rec=p["years"].get(y)
        z[sp]=rec
        after=bool(rec is not None and rec["first"]>cr["last_date"])
        z[sp+"_strictly_after"]=after
        enough=bool(after and rec["n"]>=p["source_minimum"])
        z[sp+"_sample_admitted"]=enough
        flags.append(after);sample.append(enough)
    z["both_chronology"]=all(flags);z["both_sample_admitted"]=all(sample)
    results.append(z)
eligible=[x["season"] for x in results if x["both_sample_admitted"]]
chronology=[x["season"] for x in results if x["both_chronology"]]
joint=set.intersection(*(yearsets[y] for y in eligible)) if eligible else set()
# Support is a diagnostic, not a geometric correction of the original survey design.
original_counts={1997:1298,1998:1265,1999:1299,2000:1128,2001:1270,2003:859,2004:954,2005:1209,2006:1289,2007:961,2009:1281,2010:1275,2011:1238,2012:1277,2013:1280,2014:1283,2015:1104,2016:1187,2017:1206,2018:1200,2019:1338,2020:1260}
diffs=[{"season":r["season"],"source_length_filtered":r["valid_intervals"],"published":original_counts[r["season"]],"difference":r["valid_intervals"]-original_counts[r["season"]]} for r in cruises if r["valid_intervals"]!=original_counts[r["season"]]]
result={"status":"METADATA_ONLY","source_chick_metadata":meta,"cruise_pairs":results,"common_chronology_years":chronology,"sample_admitted_years":eligible,"common_seasons":len(eligible),"temporal_gate_pass":len(eligible)>=16,"prospective_score_years_if_geometry_verified":eligible[8:],"common_geographic_10km_cells_sample_admitted_years":len(joint),"original_table1_count_discrepancies":diffs,"exact_transect_gate_pass":False,"effects_computed":False}
(out/"timing_support.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
log("SG_TIMING_SUPPORT",result)
