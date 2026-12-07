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

assert eligible==[1997,1999,2000,2001,2004,2005,2006,2007,2009,2010,2011,2012,2014,2015,2017,2018,2020]
qq=q[q.season.isin(eligible)].copy()
g=qq.groupby(["season","cell"]).ds.agg(["size","sum"])
cells=sorted(set.intersection(*(set(g.loc[y].index[(g.loc[y]["size"]>=4)&(g.loc[y]["sum"]>=2000)]) for y in eligible)))
assert len(joint)==22
from itertools import combinations
def coord(c):return np.array([int(x) for x in c.split(":")])
edges=[(a,b) for a,b in combinations(cells,2) if np.linalg.norm(coord(a)-coord(b))<=2+1e-9]
incident=set(c for e in edges for c in e)
s=qq[qq.cell.isin(cells)].groupby("season").ds.agg(["size","sum"])
whole=qq.groupby("season").ds.sum()

# The only scientific calculation starts after exact source and support validation.
import math
root=Path(__file__).parent
frozen=json.loads((root/"SOUTH_GEORGIA_FIXED_CELL_SUPPORT_READBACK.json").read_text())["result"]
assert eligible==frozen["seasons"] and cells==frozen["eligible_cells"]
assert [list(e) for e in edges]==frozen["edges"] and len(edges)==21 and len(cells)==17
assert a.Record.is_unique
assert len(incident)==len(cells) and len(joint)==22
assert len(q)==26530
assert abs(float(g.loc[(slice(None),cells),"sum"].min())-frozen["min_cell_length_m"])<1e-5
assert all(abs(float(s.loc[x["season"],"sum"])/1000-x["length_km"])<1e-7 for x in frozen["per_season"])
# Align numeric response by explicit source index, not row order after grouping.
qq["density"]=den.loc[qq.index].to_numpy(float)
zz=qq[qq.cell.isin(cells)].copy()
zz["density_distance"]=zz.density*zz.ds
tab=zz.groupby(["season","cell"]).agg(distance=("ds","sum"),weighted=("density_distance","sum"))
idx={c:i for i,c in enumerate(cells)}
W=np.zeros((len(cells),len(cells)))
for i,j in edges:W[idx[i],idx[j]]=W[idx[j],idx[i]]=1.
ncell=len(cells);ne=len(edges)
assert W.sum()==2*ne
components=[]
unseen=set(range(ncell))
while unseen:
    k=min(unseen);unseen.remove(k);stack=[k];cur=[]
    while stack:
        a0=stack.pop();cur.append(a0)
        for b0 in np.flatnonzero(W[a0]):
            if int(b0) in unseen:unseen.remove(int(b0));stack.append(int(b0))
    components.append(len(cur))
def metrics(x):
    assert np.isfinite(x).all() and (x>=0).all() and x.size==ncell
    mean=float(x.mean());dev=x-mean;ss=float(dev@dev)
    if mean<=0 or ss<=0:raise ValueError("Undefined arrangement or inequality")
    gini=float(np.abs(x[:,None]-x[None,:]).sum()/(2*ncell*ncell*mean))
    rev=x[::-1]
    assert abs(gini-float(np.abs(rev[:,None]-rev[None,:]).sum()/(2*ncell*ncell*mean)))<1e-12
    ii=float(ncell/ne*sum(dev[idx[i]]*dev[idx[j]] for i,j in edges)/ss)
    assert abs(ii-float(ncell/W.sum()*(dev@W@dev)/ss))<1e-12
    assert 0<=gini<=1
    return mean,math.log1p(mean),gini,ii
features=[]
for y in eligible:
    z=tab.loc[y].reindex(cells)
    assert len(z)==ncell and z.notna().all().all()
    mean,Q,G,I=metrics((z.weighted/z.distance).to_numpy(float))
    time=qq.loc[qq.season==y,"t"]
    mid=time.min()+(time.max()-time.min())/2
    dt=(mid-pd.Timestamp(f"{y}-01-01",tz="UTC")).total_seconds()/86400
    features.append({"season":y,"acoustic_mean_density":mean,"Q":Q,"G":G,"I":I,"survey_day_offset":dt})
f=pd.DataFrame(features)
# Exact already frozen sample roster; no arbitrary outlier removal.
response={}
for sp,k,fmt,minimum in [("macaroni","macaroni_mass/bi_mac_fledging_weight.csv","%d-%b-%y",100),("gentoo","gentoo_mass/gentoo_fledging_weights_2025.csv","%d/%m/%Y",40)]:
    d=pd.read_csv(io.BytesIO(data[k]),comment="#",dtype=str,skip_blank_lines=True)
    d.columns=[c.lower() for c in d.columns];assert list(d.columns)==["species","date","weight_kg"]
    dt=pd.to_datetime(d.date,format=fmt,errors="coerce")
    mass=n(d.weight_kg)
    ok=dt.notna()&dt.dt.year.between(1989,2025)&dt.dt.month.isin([1,2,3])&np.isfinite(mass)&(mass>0)
    e=pd.DataFrame({"year":dt[ok].dt.year.astype(int),"date":dt[ok],"mass":mass[ok]})
    ys=[]
    for y in eligible:
        h=e[e.year==y]
        assert len(h)==meta[sp]["years"][y]["n"] and len(h)>=minimum
        last=pd.Timestamp(next(z["last_acoustic"] for z in results if z["season"]==y))
        assert h.date.min()>last
        ys.append(float(h.mass.mean()))
    response[sp]=np.array(ys,float)
B=["season","survey_day_offset"]
models={"B":B,"M1":B+["Q"],"M2":B+["Q","G"],"M3":B+["Q","G","I"]}
lams=(.03,.1,.3)
folds=[]
def fit(X,y,x,lam):
    mu=X.mean(axis=0);sd=X.std(axis=0);constant=sd<=1e-12;sd[constant]=1.
    xm=(X-mu)/sd;xs=(x-mu)/sd
    # Truly constant training features contribute no prediction for a changed held feature.
    xm[:,constant]=0.;xs[constant]=0.
    ym=y.mean();ys=y.std()
    if ys<=1e-12:raise ValueError("Training response has zero variance")
    yy=(y-ym)/ys
    a=xm.T@xm/len(y)+lam*np.eye(X.shape[1])
    b=xm.T@yy/len(y)
    beta=np.linalg.solve(a,b)
    assert np.max(np.abs(a@beta-b))<1e-9
    pred=float(ym+ys*(xs@beta))
    return pred,beta,ys,np.flatnonzero(constant).tolist()
# Unit check constant-column and invariant intercept when slope is zero.
pred,beta,sd,constant=fit(np.ones((8,1)),np.arange(8.),np.array([4.]),.1)
assert abs(pred-3.5)<1e-12 and abs(beta[0])<1e-12 and constant==[0]
for sp,y in response.items():
    for lam in lams:
        for i in range(8,len(eligible)):
            row={"species":sp,"lambda":lam,"season":eligible[i],"n_train":i,"actual_kg":float(y[i]),"models":{}}
            for m,cols in models.items():
                X=f[cols].to_numpy(float)
                pred,beta,sd,const=fit(X[:i],y[:i],X[i],lam)
                err=float((pred-y[i])**2)
                row["models"][m]={"prediction_kg":pred,"squared_error_kg2":err,"standardized_squared_error":err/sd**2,
                                  "standardized_coefficients":{k:float(v) for k,v in zip(cols,beta)},
                                  "constant_training_features":[cols[j] for j in const]}
            folds.append(row)
def sum_panel(rows,m0,m1):
    a0=np.array([r["models"][m0]["squared_error_kg2"] for r in rows])
    a1=np.array([r["models"][m1]["squared_error_kg2"] for r in rows])
    gain=a0-a1
    return {"n_scored":len(gain),"mse_baseline":float(a0.mean()),"mse_extended":float(a1.mean()),"mean_gain":float(gain.mean()),
            "relative_mse_reduction":float(gain.mean()/a0.mean()) if a0.mean()>0 else None,
            "positive_years":int((gain>0).sum()),"leave_year_out_range":[float(((gain.sum()-gain)/(len(gain)-1)).min()),float(((gain.sum()-gain)/(len(gain)-1)).max())],
            "year_gains":[{"season":r["season"],"gain":float(v)} for r,v in zip(rows,gain)]}
summary={}
for sp in response:
    panels={}
    for lam in lams:
        rows=[r for r in folds if r["species"]==sp and r["lambda"]==lam]
        assert len(rows)==9
        panels[str(lam)]={m:sum_panel(rows,a,b) for m,a,b in [("quantity","B","M1"),("inequality","M1","M2"),("arrangement","M2","M3")]}
        panels[str(lam)]["arrangement"]["positive_I_coefficients"]=sum(r["models"]["M3"]["standardized_coefficients"]["I"]>0 for r in rows)
        panels[str(lam)]["arrangement"]["I_coefficient_range"]=[min(r["models"]["M3"]["standardized_coefficients"]["I"] for r in rows),max(r["models"]["M3"]["standardized_coefficients"]["I"] for r in rows)]
    h=panels["0.1"]["arrangement"]
    gate=all(v["arrangement"]["mean_gain"]>0 for v in panels.values()) and h["positive_years"]>=6 and h["leave_year_out_range"][0]>0
    summary[sp]={"panels":panels,"arrangement_gate_pass":bool(gate)}
report={"status":"CHRONOLOGICAL_TRANSFER_COMPLETE","source_verified":True,"initial_years":eligible[:8],"scored_years":eligible[8:],"n_cells":ncell,"n_edges":ne,"graph_component_sizes":sorted(components),"features":features,"annual_mass_kg":{k:v.tolist() for k,v in response.items()},"summary":summary,"both_species_gate_pass":all(v["arrangement_gate_pass"] for v in summary.values()),"folds":folds,"limits":"Fixed common sampled cells and same original study; retrospective held-later-season prediction, not causal mechanism, entire WCB biomass, true prey connectivity, future climate response or independent species/site replication."}
(out/"spatial_transfer.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
pd.DataFrame(features).assign(macaroni_mass_kg=response["macaroni"],gentoo_mass_kg=response["gentoo"]).to_csv(out/"annual_features.csv",index=False)
log("SG_SPATIAL_TRANSFER",{"status":report["status"],"initial_years":report["initial_years"],"scored_years":report["scored_years"],"n_cells":ncell,"n_edges":ne,"graph_component_sizes":sorted(components),"summary":summary,"both_species_gate_pass":report["both_species_gate_pass"]})
