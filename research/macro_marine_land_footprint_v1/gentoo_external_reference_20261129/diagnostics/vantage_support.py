import argparse
import hashlib
import json
import math
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Transformer
from trend_exposure import SOURCES, csvbytes, valid_count, source, SPECIES

METHODS={"ground","ground photo","aerial","aerial photo","uav","drone"}
PREVIOUS_ADPE={133786,161103,355996,357395,360894,369281,369981,370684,372084,376282,378382,383984,85517,382715,120196,120896,121595,122295}
def audit(root,raw):
    data={}
    for name,(_,pin) in SOURCES.items():
        data[name]=(raw/name).read_bytes()
        if hashlib.sha256(data[name]).hexdigest()!=pin:raise ValueError("Source digest "+name)
    if json.loads(data["release.json"])["version"]!="5.0":raise ValueError("Release")
    sites={r["site_id"]:r for r in csvbytes(data["sites.csv"])}
    obs=csvbytes(data["p1.csv"])+csvbytes(data["p2.csv"])
    if len(sites)!=729 or len(obs)!=5487 or len({r["id"] for r in obs})!=5487:raise ValueError("Source support")
    frame=source(root,"frame","site_tiles.csv")
    # Read key/block support only, do not inspect the climate values.
    panel=source(root,"future","primary_tile_scenarios.csv")[["tile","block"]].drop_duplicates()
    grid=panel.set_index("tile")["block"].to_dict()
    if len(grid)!=1401 or len(set(grid.values()))!=56:raise ValueError("Grid")
    proj=Transformer.from_crs(4326,3031,always_xy=True)
    tiles={}
    for sid,s in sites.items():
        if float(s["latitude"])>-60:continue
        x,y=proj.transform(float(s["longitude"]),float(s["latitude"]))
        c=math.floor((x+3500000)/10000);r=math.floor((3500000-y)/10000)
        if 0<=c<700 and 0<=r<700:tiles[sid]=r*700+c
    if not all(tiles[r.site_id]==int(r.tile) for r in frame.itertuples()):raise ValueError("Site mapping")
    rows=defaultdict(list);method_inventory=Counter();ground_all=defaultdict(list)
    for r in obs:
        if r["mapppd_version"]!="5.0":raise ValueError("Version")
        s=r["species_id"];sid=r["site_id"];t=tiles.get(sid)
        if s not in SPECIES or t not in grid or r["type"]!="nests":continue
        y=int(r["season"])
        if not 2015<=y<=2025:continue
        m=" ".join(r["vantage"].lower().split())
        method_inventory[m]+=1
        if m=="ground":ground_all[s,sid,y].append(r)
        if m in METHODS:rows[s,sid,m,y].append(r)
    selected=defaultdict(list)
    for (s,sid,m,y),rr in rows.items():
        if len(rr)!=1:continue
        r=rr[0]
        try:acc=float(r["accuracy"])
        except (ValueError,TypeError):continue
        if acc not in [1,2] or valid_count(r) is None or not r["citekey"].strip():continue
        selected[s,sid,m].append((y,r["citekey"]))
    ground=defaultdict(list)
    for (s,sid,y),rr in ground_all.items():
        if len(rr)==1 and valid_count(rr[0]) is not None and rr[0]["citekey"].strip():ground[s,sid].append(y)
    def eligible(y):return len(y)>=3 and max(y)-min(y)>=4
    ground_rosters={s:{tiles[sid] for (ss,sid),y in ground.items() if ss==s and eligible(y)} for s in SPECIES}
    if [len(ground_rosters[s]) for s in SPECIES]!=[2,11,17]:raise ValueError("Ground replay")
    candidates=[]
    for (s,sid,m),rr in selected.items():
        yy=sorted(y for y,c in rr)
        if not eligible(yy):continue
        byc=defaultdict(list)
        for y,c in rr:byc[c].append(y)
        ss=[(c,sorted(y)) for c,y in byc.items() if eligible(y)]
        ss.sort(key=lambda z:(-len(z[1]),-(max(z[1])-min(z[1])),z[0]))
        t=tiles[sid]
        candidates.append(dict(species=s,site_id=sid,site_name=sites[sid]["site_name"],tile=t,block=grid[t],method=m,n=len(yy),span=max(yy)-min(yy),years="|".join(map(str,yy)),sources="|".join(sorted(byc)),single_source=ss[0][0] if ss else "",single_source_n=len(ss[0][1]) if ss else 0,single_source_years="|".join(map(str,ss[0][1])) if ss else ""))
    c=pd.DataFrame(candidates).sort_values(["species","site_id","n","span","method"],ascending=[True,True,False,False,True])
    c["chosen"]=~c.duplicated(["species","site_id"])
    summaries=[]
    for s in SPECIES:
        d=c[c.species==s]
        baseline=ground_rosters[s]
        for label,q in [("all_eligible_methods",d),("one_method_per_site",d[d.chosen]),("one_method_single_citation",d[d.chosen & (d.single_source_n>=3)])]:
            for m,g in [("any",q)]+list(q.groupby("method")):
                v=set(g.tile);b=set(g.block);pb=sum(g.groupby("block").tile.nunique()>=2)
                summaries.append(dict(species=s,roster=label,method=m,sites=g.site_id.nunique(),tiles=len(v),blocks=len(b),pair_blocks=int(pb),added_ground_tiles=len(v-baseline),added_ground_blocks=len(b-{grid[t] for t in baseline}),added_previous_ADPE_tiles=len(v-PREVIOUS_ADPE) if s=="ADPE" else None,added_previous_ADPE_blocks=len(b-{grid[t] for t in PREVIOUS_ADPE}) if s=="ADPE" else None))
    return c,pd.DataFrame(summaries),dict(method_inventory)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("artifacts",type=Path);p.add_argument("raw",type=Path);p.add_argument("output",type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    c,s,i=audit(a.artifacts,a.raw)
    c.to_csv(a.output/"roster.csv",index=False);s.to_csv(a.output/"support.csv",index=False)
    (a.output/"inventory.json").write_text(json.dumps(i,indent=2))
    print("INVENTORY",json.dumps(i));print("SUPPORT");print(s.to_string(index=False));print("ADPE CHOSEN");print(c.query("species=='ADPE' and chosen").to_string(index=False))
