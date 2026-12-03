"""Frozen nested geographical search on existing 8148-center marine union.
Same 27 model artifacts, primary 1334 tiles and query centers within 100km.
Extend search from 2--300km to 2--500, 2--1000 and entire sampled nearshore
union; no new offshore climate data, no movement-path inference.
All historical and future periods, both directions, fixed .5/1/2 and already
frozen historical Q95. Exact replay at 100/150/300km required.
Nearest geodesic distance calculated to matching target cells, with common
query weights, not distance to target native-grid center.
Freeze before extended-domain outcomes; no causal/biological prediction.
"""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from cmip6_offshore_accessibility import native,geo_radius,SCALE,MULT

BINS=np.array([100.,150.,300.,500.,1000.])
NAMES=["within100","between100_150","between150_300","between300_500","between500_1000","beyond1000_in_union","none_union"]
def counts_one(a,z,flatq,flattile,rad,thresholds):
    # a,z: calendar-month by common-center by axis; q positions repeat
    # among tiles deliberately (each tile gets equal weight at aggregation).
    ntiles=len(rad)
    counts=np.zeros((len(thresholds),ntiles,7),dtype=np.int64)
    for mo in range(3):
        x=a[mo]/SCALE;y=z[mo]/SCALE
        unique,inv=np.unique(x[flatq],axis=0,return_inverse=True)
        order=np.argsort(inv,kind="stable")
        starts=np.searchsorted(inv[order],np.arange(len(unique)+1))
        tree=cKDTree(y)
        hits=tree.query_ball_point(unique,r=max(thresholds)+1e-10,p=np.inf)
        for k,u in enumerate(unique):
            tiles,wt=np.unique(flattile[order[starts[k]:starts[k+1]]],return_counts=True)
            h=np.asarray(hits[k],int)
            if len(h):
                clim=np.max(np.abs(y[h]-u),axis=1)
                rd=rad[np.ix_(tiles,h)]
            for i,f in enumerate(thresholds):
                keep=clim<=f+1e-10 if len(h) else np.zeros(0,bool)
                mind=rd[:,keep].min(1) if keep.any() else np.full(len(tiles),np.inf)
                cat=np.searchsorted(BINS,mind,side="left")
                cat[~np.isfinite(mind)]=6
                counts[i,tiles,cat]+=wt
    return counts

def main(root,roster,models,previous,paired,out,shard):
    out.mkdir(exist_ok=True,parents=True)
    f,b=native.frame(root)
    b=b.drop(columns=["lat","lon"],errors="ignore").merge(f[["tile","lat","lon"]],on="tile",validate="one_to_one")
    b=b.merge(pd.read_csv(roster/"common_support.csv")[["tile","expanded"]],on="tile",validate="one_to_one").query("expanded").sort_values("tile").reset_index(drop=True)
    assert len(b)==1362 and b.recorded_any.sum()==108
    frozen=json.loads((roster/"roster.json").read_text())
    data={};inst={};base=None;valid=[]
    for p in sorted(models.iterdir()):
        rec=json.loads((p/"receipt.json").read_text());m=rec["model"]
        assert m in frozen["sets"]["expanded"] and rec["status"]=="EXECUTED" and m not in data
        with np.load(p/"offshore_fields.npz",allow_pickle=False) as x:a={k:x[k] for k in x.files}
        if base is None:base={k:a[k] for k in ("sample_id","lat","lon")}
        else:assert all(np.array_equal(base[k],a[k]) for k in base)
        valid.append(a["valid"]&np.isfinite(a["mapping_km"])&(a["mapping_km"]<=100))
        data[m]=a;inst[m]=rec["institution"]
    assert set(data)==set(frozen["sets"]["expanded"]) and len(data)==27
    common=np.logical_and.reduce(valid);assert common.sum()==8148
    la,lo=base["lat"][common],base["lon"][common]
    tree=cKDTree(native.xyz(base["lat"],base["lon"]))
    # Eligibility and query membership reproduce the original gate exactly.
    mapper=np.full(len(common),-1,dtype=int);mapper[common]=np.arange(common.sum())
    entries=[]
    for t in b.itertuples():
        k=np.asarray(tree.query_ball_point(native.xyz([t.lat],[t.lon])[0],2*np.sin(320/6371.0088/2)),int)
        r=geo_radius(t.lat,t.lon,base["lat"][k],base["lon"][k]);g=(r>2)&(r<=300);k,r=k[g],r[g]
        near=r<=100;ok=common[k];n100=int((near&ok).sum());n300=int(ok.sum())
        if n100>=5 and n300>=20 and n100/max(int(near.sum()),1)>=.8 and n300/max(len(k),1)>=.8:
            q=mapper[k[near&ok]];assert (q>=0).all()
            entries.append((int(t.tile),float(t.lat),float(t.lon),q))
    support=pd.read_csv(previous/"common_tile_support.csv")
    assert set(x[0] for x in entries)==set(support.loc[support.eligible.astype(bool),"tile"])
    assert len(entries)==1334
    rad=np.stack([geo_radius(lat,lon,la,lo) for _,lat,lon,_ in entries])
    rad[rad<=2]=np.inf
    for i,(_,_,_,q) in enumerate(entries):assert np.all(rad[i,q]<=100)
    flatq=np.concatenate([x[3] for x in entries])
    flattile=np.repeat(np.arange(len(entries)),[len(x[3]) for x in entries])
    den=3*np.array([len(x[3]) for x in entries])
    cal=pd.read_csv(paired/"historical_calibration.csv").set_index("model")
    assert set(cal.index)==set(data) and np.isfinite(cal.q95).all()
    wanted=sorted(data)[shard::3];assert len(wanted)==9
    rows=[]
    for m in wanted:
        a={k:v[:,common,:] for k,v in data[m].items() if k in ("past","early","late","ssp245_2041-2060","ssp245_2081-2100","ssp585_2041-2060","ssp585_2081-2100")}
        assert len(a)==7 and all(v.shape==(3,8148,3) and np.isfinite(v).all() for v in a.values())
        scenarios=[("historical_split","2005-2014",a["early"],a["late"])]
        for exp in ("ssp245","ssp585"):
            for period in ("2041-2060","2081-2100"):
                scenarios.append((exp,period,a["past"],a[exp+"_"+period]))
        th=[(str(x),float(x)) for x in MULT]+[("historical_Q95",float(cal.loc[m,"q95"]))]
        for exp,period,past,future in scenarios:
            for direction,x,y in (("reverse",past,future),("forward",future,past)):
                cnt=counts_one(x,y,flatq,flattile,rad,[v for _,v in th])
                assert np.all(cnt.sum(2)==den[None,:]),(m,exp,period,direction)
                frac=cnt/den[None,:,None]
                for i,(label,v) in enumerate(th):
                    for j,e in enumerate(entries):
                        row=dict(tile=e[0],model=m,institution=inst[m],scenario=exp,period=period,direction=direction,threshold=label,threshold_value=v,**dict(zip(NAMES,map(float,frac[i,j]))))
                        row["none300"]=float(frac[i,j,3:].sum())
                        row["relocated_in_union"]=float(frac[i,j,3:6].sum())
                        row["none150"]=float(frac[i,j,2:].sum())
                        rows.append(row)
        print("NESTED_MODEL",m,"rows",len(rows),flush=True)
    d=pd.DataFrame(rows)
    p=pd.read_csv(paired/"tile_bidirectional.csv",dtype={"threshold":str})
    p=p[p.model.isin(wanted)]
    keys=["tile","model","scenario","period","threshold"]
    err=0.
    for direction in ("reverse","forward"):
        x=d[d.direction==direction].merge(p[keys+[direction+"_none300",direction+"_local",direction+"_none150"]],on=keys,validate="one_to_one")
        assert len(x)==len(p)==1334*9*5*4
        for col,old in (("none300","none300"),("within100","local"),("none150","none150")):
            err=max(err,float(np.max(np.abs(x[col]-x[direction+"_"+old]))))
    assert err<1e-9,err
    assert np.allclose(d.none300,d.relocated_in_union+d.none_union,atol=1e-10)
    d.to_csv(out/"tile_nested_domain.csv",index=False)
    d=d.merge(b[["tile","block","recorded_any","recorded_ADPE","recorded_CHPE","recorded_GEPE"]],on="tile",validate="many_to_one")
    metrics=NAMES+["none300","relocated_in_union","none150"]
    rows=[]
    for label,mask in [("all",np.ones(len(d),bool)),("recorded",d.recorded_any.astype(bool)),("ADPE",d.recorded_ADPE.astype(bool)),("CHPE",d.recorded_CHPE.astype(bool)),("GEPE",d.recorded_GEPE.astype(bool))]:
        x=d.loc[mask]
        for k,g in x.groupby(["model","institution","scenario","period","direction","threshold"]):
            rows.append(dict(group=label,model=k[0],institution=k[1],scenario=k[2],period=k[3],direction=k[4],threshold=k[5],tiles=g.tile.nunique(),**{v:float(g[v].mean()) for v in metrics},**{"block_"+v:float(g.groupby("block")[v].mean().mean()) for v in metrics}))
    pd.DataFrame(rows).to_csv(out/"model_nested_summary.csv",index=False)
    rec=dict(status="EXECUTED",shard=shard,models=wanted,tiles=len(entries),centers=int(common.sum()),n_rows=len(d),replay_error=err,limits="Geodesic search in already extracted nearshore union only; not whole Southern Ocean or a movement corridor.")
    (out/"receipt.json").write_text(json.dumps(rec,indent=2,allow_nan=False))
    print("NESTED_SHARD_RESULT",json.dumps(rec),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:7]),int(sys.argv[7]))
