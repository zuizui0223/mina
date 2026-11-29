import argparse
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path
from collections import defaultdict
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.stats import spearmanr
from joint_novelty import KEYS, OBS, FUT, nearest
from thermal_gap import source

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"bioval/counts"))
from assemble import SOURCES, valid_count, csvbytes
sys.path.insert(0,str(ROOT/"bioval/analysis"))
from validate import site_trends
SPECIES=["ADPE","CHPE","GEPE"]

def counts(raw,frame,panel):
    data={}
    for name,(_,pin) in SOURCES.items():
        p=raw/name
        data[name]=p.read_bytes()
        if hashlib.sha256(data[name]).hexdigest()!=pin: raise ValueError("Source digest "+name)
    if json.loads(data["release.json"])["version"]!="5.0": raise ValueError("Release")
    sites={r["site_id"]:r for r in csvbytes(data["sites.csv"])}
    obs=csvbytes(data["p1.csv"])+csvbytes(data["p2.csv"])
    if len(sites)!=729 or len(obs)!=5487 or len({r["id"] for r in obs})!=5487: raise ValueError("Source support")
    grid=panel[["tile","block"]].drop_duplicates().set_index("tile")["block"].to_dict()
    if len(grid)!=1401 or len(set(grid.values()))!=56: raise ValueError("Grid")
    proj=Transformer.from_crs(4326,3031,always_xy=True)
    tiles={}
    for sid,s in sites.items():
        if float(s["latitude"])>-60: continue
        x,y=proj.transform(float(s["longitude"]),float(s["latitude"]))
        c=math.floor((x+3500000)/10000);r=math.floor((3500000-y)/10000)
        if 0<=c<700 and 0<=r<700: tiles[sid]=700*r+c
    if not all(tiles[r.site_id]==int(r.tile) for r in frame.itertuples()): raise ValueError("Site mapping")
    groups=defaultdict(list)
    for r in obs:
        if r["mapppd_version"]!="5.0": raise ValueError("Version")
        s=r["species_id"];sid=r["site_id"];t=tiles.get(sid)
        if s not in SPECIES or r["type"]!="nests" or r["vantage"]!="ground" or t not in grid: continue
        yr=int(r["season"])
        if not 2015<=yr<=2025: continue
        groups[s,sid,yr].append(r)
    annual=[]
    for (s,sid,yr),rs in groups.items():
        if len(rs)!=1: continue
        r=rs[0];v=valid_count(r)
        if v is None or not r["citekey"].strip(): continue
        t=tiles[sid]
        annual.append(dict(species=s,site_id=sid,site_name=sites[sid]["site_name"],tile=t,block=grid[t],region=sites[sid]["region"],season=yr,valid_nest_count=v,vantage="ground",citekey=r["citekey"]))
    annual=pd.DataFrame(annual)
    trends=pd.concat([site_trends(g).assign(species=s) for s,g in annual.groupby("species")],ignore_index=True)
    ge=trends.query("species=='GEPE' and design=='all_sources'")
    if (len(ge),ge.tile.nunique(),ge.n_seasons.sum())!=(27,17,114): raise ValueError("Gentoo support mismatch")
    old=pd.read_csv(ROOT/"bioval/analysis/site_trends.csv")
    old=old.query("design=='all_sources'")
    ck=ge.merge(old,on="site_id",validate="one_to_one",suffixes=("_new","_old"))
    if len(ck)!=27 or not np.array_equal(ck.tile_new,ck.tile_old) or not np.allclose(ck.theil_sen_new,ck.theil_sen_old,atol=1e-12,rtol=0) or not np.allclose(ck.ols_new,ck.ols_old,atol=1e-12,rtol=0): raise ValueError("Gentoo slope replay mismatch")
    out=[]
    for (s,design,t,b),g in trends.groupby(["species","design","tile","block"]):
        for metric in ["theil_sen","ols"]:
            out.append(dict(species=s,cohort=design+"_"+metric,tile=t,block=b,n_sites=len(g),n_site_seasons=g.n_seasons.sum(),slope=g[metric].mean()))
    return annual,trends,pd.DataFrame(out)

def pair_stats(g,metric):
    v=g[metric].to_numpy();y=g["slope"].to_numpy()
    i,j=np.triu_indices(len(g),1)
    dx=v[j]-v[i];dy=y[j]-y[i]
    sx=np.where(abs(dx)<=1e-12,0,np.sign(dx));sy=np.where(abs(dy)<=1e-12,0,np.sign(dy))
    p=sx*sy
    return len(i),float((1+p).mean()/2),int((p==1).sum()),int((p==-1).sum()),int((p==0).sum())

def analyze(root,raw):
    panel=source(root,"future","primary_tile_scenarios.csv")
    sites=source(root,"frame","site_tiles.csv")
    frame=source(root,"frame","opportunity_tiles.csv")
    labels=frame.loc[frame.band_km==5,["tile","block"]+["recorded_"+s for s in SPECIES]]
    annual,trends,slopes=counts(raw,sites,panel)
    groups=list(panel.groupby(KEYS))
    expected=set(itertools.product(["ACCESS-CM2","BCC-CSM2-MR","CESM2"],["ssp245","ssp585"],["2041-2060","2081-2100"]))
    if {k for k,g in groups}!=expected: raise ValueError("Scenario grid")
    base=groups[0][1].sort_values("tile")
    if len(base)!=1401 or base.tile.duplicated().any() or base.block.nunique()!=56: raise ValueError("Frame")
    x=base[OBS].to_numpy(float);mu=x.mean(axis=0);sd=x.std(axis=0);z=(x-mu)/sd
    b=base.block.to_numpy();mask=b[:,None]==b[None,:]
    h=nearest(z,z,mask);threshold=np.quantile(h,.95)
    unclipped={}
    for k,g in groups:
        g=g.sort_values("tile")
        if not np.array_equal(g.tile,base.tile) or not np.array_equal(g.block,b) or not np.allclose(g[OBS],x,atol=1e-10,rtol=0): raise ValueError("Panel mismatch")
        if not g.SIC_clipped.isin([0,1]).all(): raise ValueError("Clip flag")
        unclipped[k[1:]]=unclipped.get(k[1:],np.ones(len(x),bool)) & ~g.SIC_clipped.to_numpy(bool)
    rows=[];blocks=[];joined=[]
    for k,g in groups:
        g=g.sort_values("tile"); y=g[FUT].to_numpy(float)
        if not np.isfinite(y).all(): raise ValueError("Future")
        f=nearest((y-mu)/sd,z,mask)
        env=base[["tile","block"]].copy()
        env["historical_distance"]=h;env["future_distance"]=f;env["distance_change"]=f-h;env["future_novel"]=(f>threshold+1e-12).astype(float);env["common_unclipped"]=unclipped[k[1:]]
        env=env.merge(labels,on=["tile","block"],validate="one_to_one")
        if len(env)!=1401: raise ValueError("Label frame")
        d=slopes.merge(env,on=["tile","block"],how="left",validate="many_to_one")
        if d.future_distance.isna().any(): raise ValueError("Missing climate match")
        ident=dict(zip(KEYS,k))
        joined.append(d.assign(**ident))
        for (s,cohort),g0 in d.groupby(["species","cohort"]):
            for scope,g in [("all",g0),("modern_label",g0[g0["recorded_"+s]==1]),("common_unclipped",g0[g0.common_unclipped])]:
                for metric in ["distance_change","future_distance","future_novel"]:
                    stats=[]
                    for block,u in g.groupby("block"):
                        if len(u)<2: continue
                        n,c,w,l,t=pair_stats(u,metric)
                        stats.append((block,n,c,w,l,t))
                        blocks.append(ident|dict(species=s,cohort=cohort,scope=scope,metric=metric,block=block,n_tiles=len(u),pairs=n,concordance=c,agree=w,disagree=l,ties=t))
                    cc=[v[2] for v in stats];lo=[np.mean(cc[:i]+cc[i+1:]) for i in range(len(cc))] if len(cc)>1 else []
                    p=g[g.slope>1e-12];n=g[g.slope< -1e-12];t=g[abs(g.slope)<=1e-12]
                    rows.append(ident|dict(species=s,cohort=cohort,scope=scope,metric=metric,tiles=len(g),sites=g.n_sites.sum(),all_blocks=g.block.nunique(),informative_blocks=len(stats),varying_blocks=sum(v[3]+v[4]>0 for v in stats),pairs=sum(v[1] for v in stats),concordance=np.mean(cc) if cc else np.nan,pooled=np.average(cc,weights=[v[1] for v in stats]) if cc else np.nan,lobo_min=min(lo) if lo else np.nan,lobo_max=max(lo) if lo else np.nan,spearman=spearmanr(g[metric],g.slope).statistic if g[metric].nunique()>1 and g.slope.nunique()>1 else np.nan,increasing_tiles=len(p),decreasing_tiles=len(n),tied_tiles=len(t),increase_mean=p[metric].mean(),decrease_mean=n[metric].mean(),historical_mean=g.historical_distance.mean(),future_mean=g.future_distance.mean(),novel_pct=100*g.future_novel.mean()))
    return annual,trends,slopes,pd.DataFrame(rows),pd.DataFrame(blocks),pd.concat(joined,ignore_index=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("artifacts",type=Path);p.add_argument("raw",type=Path);p.add_argument("output",type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    annual,trends,slopes,summary,blocks,joined=analyze(a.artifacts,a.raw)
    for d,n in [(annual,"annual"),(trends,"site_trends"),(slopes,"tile_slopes"),(summary,"summary"),(blocks,"blocks"),(joined,"joined")]:d.to_csv(a.output/(n+".csv"),index=False)
    print("SUPPORT");print(slopes.query("cohort=='all_sources_theil_sen'").groupby("species").agg(tiles=("tile","size"),sites=("n_sites","sum"),blocks=("block","nunique"),seasons=("n_site_seasons","sum")).to_string())
    fields=KEYS+["species","cohort","scope","tiles","sites","informative_blocks","varying_blocks","pairs","concordance","lobo_min","lobo_max","spearman","increasing_tiles","decreasing_tiles","increase_mean","decrease_mean","novel_pct"]
    print("LATE PRIMARY AND SENSITIVITY");print(summary.query("metric=='distance_change' and experiment=='ssp585' and period=='2081-2100'")[fields].round(4).to_string(index=False))
    print("PRIMARY ALL");print(summary.query("metric=='distance_change' and cohort=='all_sources_theil_sen' and scope=='all'")[fields].round(4).to_string(index=False))
