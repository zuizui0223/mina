"""Geographic presentation of already evaluated recorded breeding tiles.
Block aggregates only; no colony-level coordinates or raw breeding/track records in outputs.
No new climate search, interpolation, or all-coast result.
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

def frame(root):
    with zipfile.ZipFile(root/"frame.zip") as z:
        names=[n for n in z.namelist() if n.endswith("/opportunity_tiles.csv") or n=="opportunity_tiles.csv"]
        assert len(names)==1,names
        f=pd.read_csv(io.BytesIO(z.read(names[0]))).query("band_km==5").copy()
    assert len(f)==1722 and f.tile.is_unique
    assert f.block.notna().all() and np.isfinite(f[["lat","lon"]]).all().all()
    return f

def main(root,src,out):
    out.mkdir(parents=True,exist_ok=True)
    f=frame(root)
    d=pd.read_csv(src/"tile_transitions.csv.gz")
    q=d[(d.period=="2081-2100")&np.isclose(d.multiplier,1)&d.recorded].copy()
    assert len(q)==108*27 and q.tile.nunique()==108 and q.model.nunique()==27 and q.institution.nunique()==16
    assert q.block.nunique()==13 and q.groupby("tile").model.nunique().eq(27).all()
    assert not q.duplicated(["tile","model"]).any()
    assert q[["tile","block"]].drop_duplicates().merge(f[["tile","block"]],on=["tile","block"],validate="one_to_one").shape[0]==108
    assert np.allclose(q.wide_lo,q.both+q.lo_only) and np.allclose(q.wide_hi,q.both+q.hi_only)
    q["availability_delta"]=100*(q.wide_hi-q.wide_lo)
    metrics=["availability_delta","both","shift_sum"]
    a=q.groupby(["block","model","institution"],as_index=False)[metrics].mean()
    assert len(a)==13*27
    a["conditional_shift_km"]=a.shift_sum/a.both.replace(0,np.nan)
    n=q.groupby("block").tile.nunique().rename("n_tiles")
    b=a.groupby("block").agg(availability_delta_pp=("availability_delta","mean"),
        joint_match_fraction=("both","mean"),conditional_shift_km=("conditional_shift_km","mean"),
        defined_models=("conditional_shift_km","count")).join(n)
    b["negative_availability_models"]=a.groupby("block").availability_delta.apply(lambda x:int((x<0).sum()))
    b["positive_shift_models"]=a.groupby("block").conditional_shift_km.apply(lambda x:int((x>0).sum()))
    assert len(b)==13 and b.n_tiles.sum()==108 and b.defined_models.between(0,27).all()
    assert abs(q.availability_delta.mean()+20.6364966)<.02
    assert abs(b.availability_delta_pp.mean()+19.7329929)<.02
    # Use centroids of ALL coastal-frame tiles in each block, not penguin colony coordinates.
    tr=Transformer.from_crs("EPSG:4326","EPSG:3031",always_xy=True)
    x,y=tr.transform(f.lon.to_numpy(),f.lat.to_numpy())
    f["x_km"]=np.asarray(x)/1000;f["y_km"]=np.asarray(y)/1000
    xy=f.groupby("block")[["x_km","y_km"]].mean()
    b=b.join(xy,validate="one_to_one")
    assert b[["x_km","y_km"]].notna().all().all()
    b=b.sort_values("block")
    b.to_csv(out/"block_figure_data.csv")
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.titlesize":10,
        "svg.fonttype":"none","savefig.dpi":300})
    fig,ax=plt.subplots(1,2,figsize=(8.1,4.35),layout="constrained")
    for i,(k,label,title) in enumerate([
        ("availability_delta_pp","Availability difference (percentage points)","a  Wider-domain analogue availability"),
        ("conditional_shift_km","Conditional radial difference (km)","b  Distance to jointly matched analogues")]):
        z=ax[i];z.scatter(f.x_km,f.y_km,s=2,c="#d5d5d5",linewidths=0,zorder=1)
        valid=b[k].notna()
        # Symmetric scales allow either sign; all finite values included.
        lim=max(1,float(np.abs(b.loc[valid,k]).max()))
        p=z.scatter(b.loc[valid,"x_km"],b.loc[valid,"y_km"],c=b.loc[valid,k],
            s=25+4*b.loc[valid,"n_tiles"],cmap="RdBu_r",norm=TwoSlopeNorm(vmin=-lim,vcenter=0,vmax=lim),
            edgecolors="#333333",linewidths=.45,zorder=3)
        if (~valid).any():
            z.scatter(b.loc[~valid,"x_km"],b.loc[~valid,"y_km"],marker="x",c="#555555",s=30,zorder=3)
        z.set_aspect("equal");z.set_axis_off();z.set_title(title,loc="left",fontweight="bold")
        cb=fig.colorbar(p,ax=z,orientation="horizontal",shrink=.88,pad=.035,fraction=.07)
        cb.set_label(label)
    fig.suptitle("2081–2100 · SSP5-8.5 minus SSP2-4.5 · 1000 km search",fontsize=10)
    for ext in ("svg","png"):
        fig.savefig(out/("Figure_2_recorded_blocks."+ext),bbox_inches="tight",facecolor="white")
    plt.close(fig)
    qa=dict(tiles=108,blocks=13,models=27,institutions=16,availability_negative_blocks=int((b.availability_delta_pp<0).sum()),availability_min_pp=float(b.availability_delta_pp.min()),availability_max_pp=float(b.availability_delta_pp.max()),conditional_positive_blocks=int((b.conditional_shift_km>0).sum()),conditional_defined_blocks=int(b.conditional_shift_km.notna().sum()),defined_models_range=[int(b.defined_models.min()),int(b.defined_models.max())],conditional_shift_min_km=float(b.conditional_shift_km.min()),conditional_shift_max_km=float(b.conditional_shift_km.max()),joint_match_range=[float(b.joint_match_fraction.min()),float(b.joint_match_fraction.max())])
    (out/"block_figure_qa.json").write_text(json.dumps(qa,indent=2))
    assert (out/"Figure_2_recorded_blocks.svg").stat().st_size>1000 and (out/"Figure_2_recorded_blocks.png").read_bytes()[:8]==b"\x89PNG\r\n\x1a\n"
    print("BLOCK_FIGURE_QA",json.dumps(qa,allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
