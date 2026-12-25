"""Paired same-query scenario transitions, frozen before their readback.
Reference = identical model/month/tile historical climate vectors. No fitted niche.
Nearest analogue radius from the fixed coastal tile, not a swimming path.
All recorded tiles that meet pre-existing common support; 300km also all coast.
Conditioned on both scenarios having a match only for finite distance shifts.
Retain unconditional disappearance, gained matches, and ties separately.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT
from cmip6_radius_budget import minrad

def pairs(lo,hi,cap):
    l=lo<=cap; h=hi<=cap; both=l&h; either=l|h
    n=len(lo)
    assert n>0
    d=hi[both]-lo[both]
    tol=1e-7
    z=dict(a100_lo=float((lo<=100).mean()),a100_hi=float((hi<=100).mean()),
           a300_lo=float((lo<=300).mean()),a300_hi=float((hi<=300).mean()),
           wide_lo=float(l.mean()),wide_hi=float(h.mean()),
           both=float(both.mean()),lo_only=float((l&~h).mean()),
           hi_only=float((~l&h).mean()),neither=float((~either).mean()),
           farther=float((d>tol).sum()/n),nearer=float((d< -tol).sum()/n),
           tie=float((np.abs(d)<=tol).sum()/n),shift_sum=float(d.sum()/n),
           near_to_far=float((both&(lo<=100)&(hi>100)).mean()),
           far_to_near=float((both&(hi<=100)&(lo>100)).mean()))
    assert abs(z["both"]+z["lo_only"]+z["hi_only"]+z["neither"]-1)<1e-10
    assert abs(z["farther"]+z["nearer"]+z["tie"]-z["both"])<1e-10
    assert abs(z["wide_lo"]-z["both"]-z["lo_only"])<1e-10
    assert abs(z["wide_hi"]-z["both"]-z["hi_only"])<1e-10
    return z

def selftest():
    z=pairs(np.array([10.,150.,250.,np.inf,np.inf]),np.array([120.,80.,np.inf,240.,np.inf]),300)
    assert np.isclose(z["both"],.4) and np.isclose(z["farther"],.2)
    assert np.isclose(z["nearer"],.2) and np.isclose(z["shift_sum"],8)
    assert np.isclose(z["lo_only"],.2) and np.isclose(z["hi_only"],.2)

def main(root,roster,models,legacy,out,cap):
    selftest()
    out.mkdir(parents=True,exist_ok=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    c=pd.read_csv(roster/"common_support.csv")
    b=b.merge(c[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    assert b.block.notna().all() and b.block.astype(str).str.fullmatch(r"-?\d+:-?\d+").all(), "Expected original spatial block IDs"
    assert b.block.astype(str).nunique()==b.block.nunique()
    frozen=json.loads((roster/"roster.json").read_text())
    data={};inst={};geo=None;valid=[]
    for p in sorted(models.iterdir()):
        if not p.is_dir():continue
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert rec["status"]=="EXECUTED" and m not in data
        assert json.loads((p/"radius_replay.json").read_text())["expanded_centers"]==34135
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as z:
            a={k:z[k] for k in ["sample_id","lat","lon","valid","mapping_km","past","ssp245_2041-2060","ssp585_2041-2060","ssp245_2081-2100","ssp585_2081-2100"]}
        if geo is None:geo={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(geo[k],a[k]) for k in geo)
        data[m]=a;inst[m]=rec["institution"]
        valid.append(a["valid"]&(a["mapping_km"]<=100))
    assert set(data)==set(frozen["sets"]["expanded"]) and len(data)==27 and len(set(inst.values()))==16
    la,lo=geo["lat"],geo["lon"];tree=cKDTree(native.xyz(la,lo));common=np.logical_and.reduce(valid)
    rows=[];support=[]
    for t in b.itertuples():
        if cap==1000 and not t.recorded_any:continue
        k=np.asarray(tree.query_ball_point(native.xyz([t.lat],[t.lon])[0],2*np.sin((cap+30)/6371.0088/2)),int)
        dist=geo_radius(t.lat,t.lon,la[k],lo[k]);g=(dist>2)&(dist<=cap);k,dist=k[g],dist[g]
        near=dist<=100;ok=common[k]
        n100=int((near&ok).sum());ncap=int(ok.sum())
        keep=n100>=5 and ncap>=20 and n100/max(near.sum(),1)>=.8 and ncap/max(len(k),1)>=.8
        support.append(dict(tile=int(t.tile),block=str(t.block),recorded=bool(t.recorded_any),eligible=bool(keep),n100=n100,ncap=ncap))
        if not keep:continue
        q=k[ok&near];cc=k[ok];r=dist[ok]
        for m,a in data.items():
            for period in ("2041-2060","2081-2100"):
                ref=a["past"];l=a["ssp245_"+period];h=a["ssp585_"+period]
                for scale in MULT:
                    dl=np.concatenate([minrad(ref[j,q],l[j,cc],r,scale) for j in range(3)])
                    dh=np.concatenate([minrad(ref[j,q],h[j,cc],r,scale) for j in range(3)])
                    rows.append(dict(tile=int(t.tile),model=m,institution=inst[m],period=period,multiplier=scale,**pairs(dl,dh,cap)))
    s=pd.DataFrame(support);s.to_csv(out/"support.csv",index=False)
    d=pd.DataFrame(rows)
    assert len(d)>0 and d.groupby("tile").size().eq(27*2*len(MULT)).all()
    # Marginals at 100 and 300km must reproduce exact original estimates on shared tiles.
    old=pd.read_csv(legacy)
    old=old[old.scenario.isin(["ssp245","ssp585"])]
    k=["tile","model","period","multiplier"]
    errs=[];nmatch=None
    for sce,side in [("ssp245","lo"),("ssp585","hi")]:
        z=d.merge(old[old.scenario==sce][k+["local","none300"]],on=k,validate="one_to_one")
        assert len(z)>0
        errs.extend([float((z["a100_"+side]-z.local).abs().max()),float((z["a300_"+side]-(1-z.none300)).abs().max())])
        if nmatch is None:nmatch=z.tile.nunique()
        assert z.tile.nunique()==nmatch
    assert max(errs)<1e-8,errs
    if cap==300:assert nmatch==d.tile.nunique()==1334
    print("PAIRED_MARGINAL_REPLAY",json.dumps(dict(max_error=max(errs),matched_tiles=int(nmatch),eligible=int(d.tile.nunique()),recorded=int(s.loc[s.eligible&s.recorded,"tile"].nunique()))),flush=True)
    d=d.merge(s[["tile","block","recorded"]],on="tile",validate="many_to_one")
    d.to_csv(out/"tile_transitions.csv.gz",index=False,compression="gzip")
    metrics=[v for v in d if v not in ["tile","block","recorded","model","institution","period","multiplier"]]
    key=["model","institution","period","multiplier"]
    frames=[]
    for label,mask in [("all",np.ones(len(d),bool)),("recorded",d.recorded)]:
        if cap==1000 and label=="all":continue
        x=d[mask]
        for w in ("tile_equal","block_equal"):
            by=x.groupby(key,as_index=False)[metrics].mean() if w=="tile_equal" else x.groupby(key+["block"],as_index=False)[metrics].mean().groupby(key,as_index=False)[metrics].mean()
            # Ratios after weighted unconditional numerators and denominators; no imputation.
            for v in ("farther","nearer","tie","near_to_far","far_to_near","shift_sum"):
                by["cond_"+v]=by[v]/by.both.replace(0,np.nan)
            by["cond_net_farther"]=by.cond_farther-by.cond_nearer
            by["group"]=label;by["weighting"]=w
            by["n_tiles"]=x.tile.nunique();by["n_blocks"]=x.block.nunique()
            frames.append(by)
    z=pd.concat(frames,ignore_index=True)
    z.to_csv(out/"model_transitions.csv",index=False)
    show=metrics+["cond_"+v for v in ("farther","nearer","tie","near_to_far","far_to_near","shift_sum")]+["cond_net_farther"]
    results=[]
    for (g,w,p,f),a in z.groupby(["group","weighting","period","multiplier"]):
        assert len(a)==27
        item=dict(cap=cap,group=g,weighting=w,period=p,multiplier=float(f),tiles=int(a.n_tiles.iloc[0]),blocks=int(a.n_blocks.iloc[0]))
        for v in show:
            vals=a[v].dropna()
            item[v]=float(vals.mean()) if len(vals) else None
        for v in ("cond_shift_sum","cond_net_farther"):
            vals=a[v].dropna();ins=a.dropna(subset=[v]).groupby("institution")[v].mean()
            item[v+"_defined_models"]=int(len(vals))
            item[v+"_positive_models"]=int((vals>1e-9).sum())
            item[v+"_negative_models"]=int((vals< -1e-9).sum())
            item[v+"_institution_equal"]=float(ins.mean()) if len(ins) else None
        results.append(item)
    (out/"summary.json").write_text(json.dumps(results,indent=2,allow_nan=False))
    print("PAIRED_QUERY_PRIMARY",json.dumps([a for a in results if a["multiplier"]==1],allow_nan=False),flush=True)
    print("PAIRED_QUERY_SENSITIVITY",json.dumps([a for a in results if a["group"]=="recorded" and a["weighting"]=="block_equal" and a["period"]=="2081-2100"],allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:6]),int(sys.argv[6]))
