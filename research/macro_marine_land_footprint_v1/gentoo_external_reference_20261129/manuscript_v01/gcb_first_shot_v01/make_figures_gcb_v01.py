"""Build v0.2 figure panels from pinned executed artifacts; no new fitted models."""
import argparse, hashlib, json, zipfile
from pathlib import Path
from pyproj import Transformer, Geod
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PINS={
15249745700:"5f883169cc78726d80f17a9427738a28da87a139233e049fe9201b83795e765f",
15249532378:"2c0fea532599e03b8a0f61b3833431d39fa48069b00dc716b246719c1a612049",
15312730576:"58616f46bab484829604fdc4033451307542a0c8e90416de0881efdc68bae801",
15318290508:"e91a2b049bce5326f8c3b6efb8f42339b61cac24006d337a604ce4d1009af551",
15312268840:"d9b4f50461b36e2ab2f063f7c40bb5cf8ccfed2480e567416b6a8dad21ebb576"}
BLOBS={"npp_results.csv":"dfc1979cb9cf189fdc36544e2170dc7c03a305c3","foodweb_results.csv":"24daaa0e2b4ec4501ae72fbc4d811545072d8a7a","krill_results.csv":"4175665890e3b6479d4e0566eb63e0cf8618a3f8"}
MODELS=["ACCESS-CM2","BCC-CSM2-MR","CESM2"]
SHORT=["ACCESS","BCC","CESM2"]
SPECIES=["ADPE","CHPE","GEPE"];NAMES=["Adélie","Chinstrap","Gentoo"]
COLORS=["#477c9d","#b76c43","#628b79"]
NOVEL="#ad6653";AGREE="#d2a459";FAMILIAR="#729aa0"
plt.rcParams.update({"font.size":10,"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,"axes.labelsize":10,"axes.titlesize":11,"svg.fonttype":"none","figure.dpi":130})

def main(inputs,out):
    out.mkdir(parents=True,exist_ok=True)
    archives={}
    for aid,pin in PINS.items():
        p=inputs/(str(aid)+".zip")
        assert hashlib.sha256(p.read_bytes()).hexdigest()==pin,aid
        z=zipfile.ZipFile(p);assert z.testzip() is None
        archives[aid]=z
    def csv(aid,name):
        return pd.read_csv(archives[aid].open(name))
    def js(aid,name):return json.load(archives[aid].open(name))
    def snapshot(name):
        p=Path(__file__).parent.parent/"figure_inputs"/name;b=p.read_bytes()
        assert hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==BLOBS[name],name
        return pd.read_csv(p)
    def save(fig,name):
        fig.savefig(out/(name+".png"),dpi=220,bbox_inches="tight")
        fig.savefig(out/(name+".svg"),bbox_inches="tight")
        plt.close(fig)
    def pointplot(ax,labels,est,lo,hi,xlabel,title,color="#477c9d"):
        e=np.asarray(est,float);l=np.asarray(lo,float);h=np.asarray(hi,float)
        y=np.arange(len(e))[::-1]
        ax.axvline(0,color="0.55",lw=.8,ls="--")
        ax.errorbar(e,y,xerr=np.vstack([e-l,h-e]),fmt="o",color=color,capsize=3,ms=5)
        ax.set_yticks(y,labels);ax.set_xlabel(xlabel);ax.set_title(title,loc="left",fontweight="bold")
    # Reproject display centres only. Original tile IDs, analytical grid and stock values remain unchanged.
    to_ll=Transformer.from_crs(3031,4326,always_xy=True)
    to_ea=Transformer.from_crs(4326,6932,always_xy=True)
    geod=Geod(ellps="WGS84")
    def xy(tile):
        v=np.asarray(tile,int)
        lon,lat=to_ll.transform(-3500000+(v%700+.5)*10000,3500000-(v//700+.5)*10000)
        x,y=to_ea.transform(lon,lat)
        return x/1000,y/1000
    def project(lon,lat):
        x,y=to_ea.transform(lon,lat)
        return np.asarray(x)/1000,np.asarray(y)/1000
    def map_axes(ax):
        ax.set_aspect("equal");ax.set_xlim(-3650,3650);ax.set_ylim(-3650,3650)
        ax.set_xticks([]);ax.set_yticks([])
        for spine in ax.spines.values():spine.set_visible(False)
        for lat in [-80,-70,-60]:
            lon=np.linspace(-180,180,361);x,y=project(lon,np.full(361,lat))
            ax.plot(x,y,color=".86",lw=.65,zorder=0)
            tx,ty=project(-145,lat);ax.text(tx,ty,f"{abs(lat)}°S",fontsize=7,color=".42",ha="center",va="center",bbox={"facecolor":"white","edgecolor":"none","pad":.4},zorder=1)
        for lon in [0,45,90,135,180,-135,-90,-45]:
            lat=np.linspace(-90,-60,121);x,y=project(np.full(121,lon),lat)
            ax.plot(x,y,color=".88",lw=.55,zorder=0)
            lx,ly=project(lon,-58.9)
            label="0°" if lon==0 else "180°" if lon==180 else f"{abs(lon)}°"+("E" if lon>0 else "W")
            ax.text(lx,ly,label,ha="center",va="center",fontsize=7,color=".4")
        # Local geodesic scale bar at a stated position (equal-area is not equidistant).
        x0,y0=project(-135,-62)
        lon1,lat1,_=geod.fwd(-135,-62,90,1000000)
        x1,y1=project(lon1,lat1)
        ax.plot([x0,x1],[y0,y1],lw=2,color=".25",solid_capstyle="butt")
        ax.text((x0+x1)/2,(y0+y1)/2-170,"1,000 km",ha="center",va="top",fontsize=7,color=".25",bbox={"facecolor":"white","edgecolor":"none","pad":.5})
        ax.set_xlabel("Equal-area display (EPSG:6932)",fontsize=8,labelpad=0)
    # Figure 1: measured polynya distribution and matched geography.
    p=csv(15249745700,"shared_aug_oct_tiles.csv");assert len(p)==1525
    v=js(15249745700,"result.json")["analyses"][0];assert v["mode"]=="shared_aug_oct"
    m=js(15249532378,"result.json")["results"][0]
    r=js(15249532378,"residual.json")["models"]
    fit=next(x["fit"] for x in r if x["mode"]=="shared_aug_oct" and x["model"]=="marine_terrain" and x["group"]=="modern")
    matched=[next(x for x in m["comparisons"] if x["species"]==sp and x["design"]=="primary") for sp in SPECIES]
    assert [x["matched_tiles"] for x in matched]==[28,59,35]
    fig,axes=plt.subplots(1,3,figsize=(13,4.1),layout="constrained")
    ax=axes[0];sc=ax.scatter(*xy(p.tile),c=p.p100,s=7,cmap="viridis",linewidths=0);map_axes(ax)
    fig.colorbar(sc,ax=ax,shrink=.68,label="Coastal polynya fraction (%)")
    ax.set_title("a  Historical coastal geography",loc="left",fontweight="bold")
    a=axes[1];vals=100*np.array([v["global_p100_regression"]["R2"],v["within_block_p100_regression"]["R2"],fit["R2"]])
    a.barh(np.arange(3)[::-1],vals,color=COLORS);a.set_yticks(np.arange(3)[::-1],["Global marine\n(n=1,525)","Within-block marine\n(n=1,525)","Marine + terrain\n(n=1,323)"]);a.set_xlim(0,25);a.set_xlabel("Explained variance (%)")
    for i,val in enumerate(vals):a.text(val+.5,2-i,f"{val:.2f}",va="center",fontsize=9)
    a.set_title("b  Linear redundancy",loc="left",fontweight="bold")
    d=[x["metrics"]["p100"] for x in matched]
    pointplot(axes[2],[f"{s} ({x['matched_tiles']})" for s,x in zip(NAMES,matched)],[x["difference"] for x in d],[x["lobo_min"] for x in d],[x["lobo_max"] for x in d],"Recorded minus matched P100 (pp)","c  Local breeding geography")
    axes[2].set_xlabel("Recorded minus matched P100 (pp)\nLOBO ranges, not confidence intervals",fontsize=9)
    save(fig,"Fig2_present_marine_geography")
    # Figure 2: different physical and biological estimands, separate scales.
    n=snapshot("npp_results.csv").set_index("outcome");f=snapshot("foodweb_results.csv");k=snapshot("krill_results.csv")
    fig,axs=plt.subplots(2,2,figsize=(12,7.3),layout="constrained")
    broad=n.loc["summer_open_water"]
    # Colony values are the explicit V38b decision readback at pinned revision 63e5374.
    pointplot(axs[0,1],["Coastal tiles (19,825)","Colonies, site/year (439)","Colonies, site/region-year (439)"],[10*broad.beta_per_pp,9.759,2.485],[10*broad.ci_lower,-6.905,-15.149],[10*broad.ci_upper,26.423,20.119],"Summer open-water change (pp / 10 pp P100)","b  Seasonal open water")
    nn=n.loc[["gap_NPP","gap_NPP_given_open_water","original_NPP_shared"]]
    pointplot(axs[1,0],["Reconstructed (14,664)","+ open water (14,664)","Original, shared (7,751)"],100*np.expm1(10*nn.beta_per_pp),100*np.expm1(10*nn.ci_lower),100*np.expm1(10*nn.ci_upper),"Estimated NPP change (% / 10 pp P100)","c  Estimated primary production")
    ff=f[(f.cohort=="NPP3")&f.model.isin(["M_SP","M_SP+OW","M_SP+NPP","M_SP+OW+NPP","M_SP+OW+NPP_R1000"])].set_index("model").loc[["M_SP","M_SP+OW","M_SP+NPP","M_SP+OW+NPP","M_SP+OW+NPP_R1000"]]
    pointplot(axs[0,0],["Baseline","+ open water","+ NPP","+ both","+ both, calibration mean"],ff.beta_per_10pp,ff.lo,ff.hi,"Optical δ¹⁵N proxy (‰ / 10 pp P100)","a  Adélie optical proxy (same 399 rows)")
    kk=k.set_index("design").loc[["exact_equal_tile_season","month_known_100km","mirror_exact_equal_tile_season"]]
    pointplot(axs[1,1],["Exact day (110)","Month known (389)","PAL mirror (162)"],kk.beta_per_pp,kk.lo,kk.hi,"Log(1 + density) / 1 pp P100","d  Krill density")
    fig.suptitle("Separate observational panels; 95% deletion intervals",fontsize=12)
    save(fig,"Fig1_seasonal_foodweb_evidence")
    # Figure 3: physical novelty and fixed stock.
    j=csv(15312730576,"joint_summary.csv").query("mode=='held_block' and q==.95 and interval=='full_range' and experiment=='ssp585' and period=='2081-2100'")
    future=j.query("time=='future'").set_index("model").loc[MODELS]
    hist=j.query("time=='historical'").iloc[0]
    a=csv(15318290508,"tiles.csv");a=a.query("experiment=='ssp585' and period=='2081-2100'")
    flags=a.pivot(index="tile",columns="model",values="novel").loc[:,MODELS]
    assert flags.shape==(1401,3) and not flags.isna().any().any()
    assert flags.isin([True,False,0,1]).all().all()
    count=flags.astype(int).sum(axis=1);assert int((count==3).sum())==740
    c=csv(15318290508,"consensus.csv").query("distance=='held_block' and q==.95 and scope=='all'")
    fig,axs=plt.subplots(1,3,figsize=(14,4.7),layout="constrained",gridspec_kw={"width_ratios":[1.2,1.15,1.15]})
    ax=axs[0];b=pd.concat([hist.to_frame().T,future.reset_index()],ignore_index=True)
    base=np.zeros(4)
    for col,label,color in [("neither_pct","Neither","#b9c9c8"),("joint_only_pct","Joint only",AGREE),("both_pct","Both",NOVEL),("marginal_only_pct","Marginal only","#697a90")]:
        v=b[col].astype(float).to_numpy();ax.bar(np.arange(4),v,bottom=base,label=label,color=color,width=.68);base+=v
    assert np.allclose(base,100)
    ax.set_xticks(range(4),["Historical"]+SHORT,rotation=20,ha="right");ax.set_ylabel("Coastal tiles (%)");ax.set_ylim(0,100);ax.legend(fontsize=8,loc="upper center",bbox_to_anchor=(.5,-.23),ncol=2)
    ax.set_title("a  Marginal vs joint novelty",loc="left",fontweight="bold")
    ax=axs[1]
    for m,label,color in [(count==0,"0 models",FAMILIAR),((count>0)&(count<3),"1–2 models",AGREE),(count==3,"3 models",NOVEL)]:
        ax.scatter(*xy(count.index[m]),s=8,color=color,linewidths=0,label=label)
    map_axes(ax);ax.legend(fontsize=8,loc="upper center",bbox_to_anchor=(.5,-.13),ncol=3)
    ax.set_title("b  Late SSP5-8.5 agreement",loc="left",fontweight="bold")
    ax=axs[2];order=[("ssp245","2041-2060"),("ssp245","2081-2100"),("ssp585","2041-2060"),("ssp585","2081-2100")]
    base=np.zeros(4)
    for name,label,color in [("all_novel","3 models",NOVEL),("disagree","1–2 models",AGREE),("all_non_novel","0 models",FAMILIAR)]:
        vv=c.query("category==@name").set_index(["experiment","period"]).loc[order,"area_pct"].to_numpy()
        ax.bar(np.arange(4),vv,bottom=base,color=color,width=.7);base+=vv
    assert np.allclose(base,100)
    ax.set_xticks(range(4),["245 mid","245 late","585 mid","585 late"],rotation=20,ha="right");ax.set_ylim(0,100);ax.set_ylabel("Projected mapped rock area (%)")
    ax.set_title("c  Terrestrial stock exposure",loc="left",fontweight="bold")
    ax.text(3,25,"50.2%",ha="center",color="white",fontweight="bold")
    save(fig,"Fig3_marine_novelty_and_land_stock")
    # Figure 4: compare recorded range and local background; common block support.
    s=csv(15312268840,"species_exposure.csv").query("mode=='held_block' and q==.95 and scope=='all' and experiment=='ssp585' and period=='2081-2100'")
    cb=csv(15312268840,"common_block.csv").query("mode=='held_block' and q==.95 and scope=='all' and experiment=='ssp585' and period=='2081-2100' and labels=='shared_retained'")
    fig,axs=plt.subplots(1,3,figsize=(13.5,4.3),layout="constrained")
    ax=axs[0]
    for i,m in enumerate(MODELS):
        d=s.query("model==@m and weighting=='tile'").set_index("species").loc[SPECIES]
        ax.scatter(d.future,np.arange(3)+(i-1)*.17,label=SHORT[i],color=COLORS[i],s=40)
    ax.set_yticks(range(3),[f"{n} ({c})" for n,c in zip(NAMES,[31,62,37])]);ax.invert_yaxis();ax.set_xlim(-3,103);ax.set_xlabel("Novel recorded tiles (%)");ax.legend(fontsize=8,loc="center left",bbox_to_anchor=(.03,.42),frameon=False)
    ax.set_title("a  Recorded ranges",loc="left",fontweight="bold")
    ax=axs[1]
    for i,m in enumerate(MODELS):
        g=s.query("model==@m");r=g.query("weighting=='block'").set_index("species").loc[SPECIES];v=g.query("weighting=='local_background'").set_index("species").loc[SPECIES]
        yy=np.arange(3)+(i-1)*.17
        for y,x1,x2 in zip(yy,r.future,v.future):ax.plot([x1,x2],[y,y],color=COLORS[i],lw=1)
        ax.scatter(r.future,yy,color=COLORS[i],s=30);ax.scatter(v.future,yy,facecolors="white",edgecolors=COLORS[i],s=30)
    ax.set_yticks(range(3),NAMES);ax.invert_yaxis();ax.set_xlim(-3,103);ax.set_xlabel("Novel tiles (%), equal block weights");ax.set_title("b  Recorded vs local background",loc="left",fontweight="bold")
    ax.set_xlabel("Novel tiles (%), equal block weights\nFilled: recorded; open: background",fontsize=9)
    ax=axs[2];pairs=["ADPE-CHPE","ADPE-GEPE","CHPE-GEPE"]
    ax.axvline(0,ls="--",lw=.8,color=".5")
    for i,m in enumerate(MODELS):
        d=cb.query("model==@m").set_index("pair").loc[pairs];y=np.arange(3)+(i-1)*.18
        ax.errorbar(d.delta,y,xerr=np.maximum(0,np.array([d.delta-d.delta_lobo_min,d.delta_lobo_max-d.delta])),fmt="o",capsize=3,color=COLORS[i],ms=4)
    ax.set_yticks(range(3),["Adélie − chinstrap (3)","Adélie − gentoo (4)","Chinstrap − gentoo (4)"]);ax.invert_yaxis();ax.set_xlabel("Difference in novelty change (pp)");ax.set_title("c  Common-region contrasts",loc="left",fontweight="bold")
    ax.set_xlabel("Difference in novelty change (pp)\nLOBO ranges; discriminating blocks in ()",fontsize=9)
    save(fig,"Fig4_species_geography")
    (out/"receipt.json").write_text(json.dumps({"status":"FIGURES_FROM_PINNED_OUTPUTS","input_sha256":PINS,"input_git_blobs":BLOBS,"figure_files":sorted(p.name for p in out.glob("*") if p.suffix in [".png",".svg"]),"note":"Fig1b colony scale values from V38b decision 63e53748; distinct designs, no direct coefficient comparison test. Maps show the same analytical EPSG:3031 tile centres reprojected to equal-area EPSG:6932; no continuous coastline is implied. Stock values remain original projected EPSG:3031 areas. LOBO ranges in F2/F4 not CIs."},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("inputs",type=Path);p.add_argument("output",type=Path);a=p.parse_args();main(a.inputs,a.output)
