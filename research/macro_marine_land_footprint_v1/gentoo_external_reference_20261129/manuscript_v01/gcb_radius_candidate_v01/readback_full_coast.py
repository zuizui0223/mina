"""Read back the completed full-radius and paired full-coast results.
No new model search, no new hypotheses. Separate mapping-support attrition from
differences on the same coastal tiles. Native mapping changes also change the
valid marine reference/candidate centres; do not call this pure remapping.
"""
import sys,json,io,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Transformer
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

P="2081-2100"
KEY=["tile","model","institution","multiplier"]
def read_radius(path):
    s=pd.read_csv(path/"support.csv")
    assert s.tile.is_unique
    assert s.recorded_any.isin([True,False,0,1]).all()
    pieces=[]
    cols=["tile","model","institution","scenario","period","multiplier","radius_km","access"]
    for d in pd.read_csv(path/"tile_radius.csv.gz",usecols=cols,chunksize=300000):
        a=d[(d.period==P)&(d.radius_km==1000)&d.scenario.isin(["ssp245","ssp585"])]
        if len(a):pieces.append(a.copy())
    x=pd.concat(pieces,ignore_index=True)
    assert not x.duplicated(KEY+["scenario"]).any()
    assert x.model.nunique()==27 and x.institution.nunique()==16
    assert x.groupby("tile").size().eq(27*2*3).all()
    assert set(x.tile)==set(s.loc[s.eligible,"tile"])
    w=x.pivot(index=KEY,columns="scenario",values="access").reset_index()
    assert w[["ssp245","ssp585"]].notna().all().all()
    w["delta"]=w.ssp585-w.ssp245
    return w.merge(s[["tile","recorded_any"]],on="tile",validate="many_to_one")
def summarize(x,cut,comparison,group):
    out=[]
    for scale,g in x.groupby("multiplier"):
        z=g.groupby(["model","institution"],as_index=False)[["ssp245","ssp585","delta"]].mean()
        assert len(z)==27
        out.append(dict(cutoff_km=cut,comparison=comparison,group=group,multiplier=float(scale),
            tiles=int(g.tile.nunique()),moderate_pct=float(z.ssp245.mean()*100),high_pct=float(z.ssp585.mean()*100),
            delta_pp=float(z.delta.mean()*100),negative_models=int((z.delta< -1e-12).sum()),
            equal_institution_delta_pp=float(z.groupby("institution").delta.mean().mean()*100)))
    return out
def frame(root):
    with zipfile.ZipFile(root/"frame.zip") as z:
        names=[n for n in z.namelist() if n.endswith("/opportunity_tiles.csv") or n=="opportunity_tiles.csv"]
        assert len(names)==1
        f=pd.read_csv(io.BytesIO(z.read(names[0]))).query("band_km==5").copy()
    assert len(f)==1722 and f.tile.is_unique
    assert f.block.notna().all()
    return f
def main(root,radii,shards,out):
    out.mkdir(exist_ok=True,parents=True)
    data={c:read_radius(radii/str(c)) for c in (100,75,50)}
    assert [data[c].tile.nunique() for c in (100,75,50)]==[1346,1124,86]
    assert [data[c].loc[data[c].recorded_any,"tile"].nunique() for c in (100,75,50)]==[108,77,4]
    rows=[]
    for cutoff,x in data.items():
        for label,mask in [("all",np.ones(len(x),bool)),("recorded",x.recorded_any)]:
            rows+=summarize(x[mask],cutoff,"own_support",label)
    for strict in (75,50):
        common=set(data[100].tile)&set(data[strict].tile)
        for cut in (100,strict):
            x=data[cut][data[cut].tile.isin(common)]
            for label,mask in [("all",np.ones(len(x),bool)),("recorded",x.recorded_any)]:
                if mask.sum():rows+=summarize(x[mask],cut,f"shared_100_{strict}",label)
    s=pd.DataFrame(rows);s.to_csv(out/"mapping_sensitivity.csv",index=False)
    # Exact marginal replay from the independent paired implementation.
    a=pd.concat([pd.read_csv(p/"tile_transitions.csv.gz") for p in sorted(shards.iterdir())],ignore_index=True)
    a=a[a.period==P].copy()
    assert a.tile.nunique()==1346 and a.model.nunique()==27 and a.block.nunique()==55
    assert len(a)==1346*27*3 and not a.duplicated(KEY).any()
    q=a.merge(data[100][KEY+["ssp245","ssp585"]],on=KEY,validate="one_to_one")
    assert len(q)==len(a)==len(data[100])
    err=max(float((q.wide_lo-q.ssp245).abs().max()),float((q.wide_hi-q.ssp585).abs().max()))
    assert err<1e-8,err
    d=a[np.isclose(a.multiplier,1)].copy()
    assert d.recorded.isin([True,False,0,1]).all()
    d["delta_pp"]=100*(d.wide_hi-d.wide_lo)
    b=d.groupby(["block","model","institution"],as_index=False)[["delta_pp","both","shift_sum"]].mean()
    b["conditional_shift_km"]=b.shift_sum/b.both.replace(0,np.nan)
    g=b.groupby("block").agg(availability_delta_pp=("delta_pp","mean"),
        conditional_shift_km=("conditional_shift_km","mean"),joint_match_fraction=("both","mean"),
        defined_models=("conditional_shift_km","count"))
    g=g.join(d.groupby("block").tile.nunique().rename("n_tiles"))
    g=g.join(d[d.recorded].groupby("block").tile.nunique().rename("n_recorded")).fillna({"n_recorded":0})
    assert len(g)==55 and g.n_tiles.sum()==1346 and g.n_recorded.sum()==108
    f=frame(root)
    assert d[["tile","block"]].drop_duplicates().merge(f[["tile","block"]],on=["tile","block"],validate="one_to_one").shape[0]==1346
    tr=Transformer.from_crs("EPSG:4326","EPSG:3031",always_xy=True)
    x,y=tr.transform(f.lon.to_numpy(),f.lat.to_numpy())
    f["x_km"]=np.asarray(x)/1000;f["y_km"]=np.asarray(y)/1000
    g=g.join(f.groupby("block")[["x_km","y_km"]].mean(),validate="one_to_one")
    assert g[["x_km","y_km"]].notna().all().all()
    g.to_csv(out/"full_coast_block_figure_data.csv")
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"svg.fonttype":"none","savefig.dpi":300})
    fig,axs=plt.subplots(1,2,figsize=(8.15,4.45),layout="constrained")
    for ax,col,label,title in zip(axs,["availability_delta_pp","conditional_shift_km"],
        ["Availability difference (percentage points)","Conditional radial difference (km)"],
        ["a  Wider-domain analogue availability","b  Distance to jointly matched analogues"]):
        ax.scatter(f.x_km,f.y_km,s=2,c="#d5d5d5",linewidths=0,zorder=1)
        valid=g[col].notna();lim=max(1,float(g.loc[valid,col].abs().max()))
        p=ax.scatter(g.loc[valid,"x_km"],g.loc[valid,"y_km"],s=14+2.3*g.loc[valid,"n_tiles"],
            c=g.loc[valid,col],cmap="RdBu_r",norm=TwoSlopeNorm(vmin=-lim,vcenter=0,vmax=lim),
            edgecolor="#333333",linewidths=.35,zorder=3)
        if (~valid).any():ax.scatter(g.loc[~valid,"x_km"],g.loc[~valid,"y_km"],marker="x",c="#555555",s=24)
        rec=valid&(g.n_recorded>0)
        ax.scatter(g.loc[rec,"x_km"],g.loc[rec,"y_km"],s=35+2.3*g.loc[rec,"n_tiles"],facecolors="none",edgecolors="#222222",linewidths=.9,zorder=4)
        ax.set_aspect("equal");ax.set_axis_off();ax.set_title(title,loc="left",fontweight="bold",fontsize=10)
        fig.colorbar(p,ax=ax,orientation="horizontal",shrink=.88,pad=.035,fraction=.07).set_label(label)
    fig.suptitle("All eligible coastal blocks · SSP5-8.5 minus SSP2-4.5 · 2081–2100",fontsize=10)
    for ext in ("svg","png"):fig.savefig(out/("Figure_S2_full_coast."+ext),bbox_inches="tight",facecolor="white")
    plt.close(fig)
    report=dict(marginal_replay_max_error=err,tiles=1346,recorded=108,blocks=55,
        availability_negative_blocks=int((g.availability_delta_pp<0).sum()),
        conditional_defined_blocks=int(g.conditional_shift_km.notna().sum()),
        conditional_positive_blocks=int((g.conditional_shift_km>0).sum()),
        defined_model_range=[int(g.defined_models.min()),int(g.defined_models.max())],
        mapping_standard=s[s.multiplier==1].to_dict("records"))
    (out/"final_readback.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("FINAL_READBACK",json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:5]))
