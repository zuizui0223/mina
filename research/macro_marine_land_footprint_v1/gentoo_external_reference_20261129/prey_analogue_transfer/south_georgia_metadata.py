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
log("SG_ACOUSTIC_META",a_meta)
weights={}
for label,k in [("macaroni","macaroni_mass/bi_mac_fledging_weight.csv"),("gentoo","gentoo_mass/gentoo_fledging_weights_2025.csv")]:
    raw=data[k].decode("utf-8-sig");comments=[l[:500] for l in raw.splitlines() if l.lstrip().startswith("#")]
    d=pd.read_csv(io.StringIO(raw),comment="#",dtype=str,skip_blank_lines=True)
    cols=list(d.columns);cols_norm={re.sub(r"[^a-z0-9]","",c.lower()):c for c in cols}
    res={"rows":len(d),"headers":cols,"comments":comments[:25],"nonmissing":{str(k):int(v) for k,v in d.notna().sum().items()}}
    # Explicit named date and mass fields only; absent definitions hold.
    dc=[c for c in cols if re.search(r"(^date$|date.*(weigh|measure)|^weigh.*date|^sample.*date|^date.*sample)",c.strip(),re.I)]
    wc=[c for c in cols if re.search(r"weight|mass",c,re.I) and not re.search(r"unit|method|date",c,re.I)]
    res["date_candidates"]=dc;res["mass_candidates"]=wc
    if len(dc)==1:
        # Date syntax diagnosis only; no chosen timezone shift or year-label assumption.
        s=d[dc[0]].dropna().astype(str)
        res["date_format_patterns"]={str(k):int(v) for k,v in s.str.replace(r"\d","d",regex=True).value_counts().head(12).items()}
        for dayfirst in (True,False):
            dt=pd.to_datetime(s,format="mixed",errors="coerce",dayfirst=dayfirst)
            res["parse_dayfirst_"+str(dayfirst)]={"parsed":int(dt.notna().sum()),"min":date_string(dt.min()),"max":date_string(dt.max()),"months":{str(k):int(v) for k,v in dt.dt.month.value_counts().sort_index().items()}}
    # Report only valid numeric measurement flags if one explicit column is found.
    if len(wc)==1:
        v=n(d[wc[0]])
        res["finite_positive_mass_flag_rows"]=int((np.isfinite(v)&(v>0)).sum())
    weights[label]=res
    log("SG_CHICK_META",{"species":label,**res})
result={"status":"SOURCE_METADATA_ONLY","acoustic":a_meta,"chicks":weights,"all_pins_verified":True,"exact_common_transect_support":False,"effect_estimates_computed":False}
(out/"metadata.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
log("SG_METADATA_GATE",{"status":result["status"],"all_pins_verified":True,"exact_common_transect_support":False,"effect_estimates_computed":False})
