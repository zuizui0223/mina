"""Fixed historical query roster and native target support; output absolute and conditional recovery."""
import json,sys,zipfile,io,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from pyproj import Geod
O=Path("warming_output"); model,scenario=sys.argv[1:3]
def readbase():
    with zipfile.ZipFile("baseline.zip") as z:
        n=[x for x in z.namelist() if Path(x).name=="vertical_fields.npz"];assert len(n)==1
        with np.load(io.BytesIO(z.read(n[0])),allow_pickle=False) as a:return dict(a)
a=readbase()
with np.load(O/"future_fields.npz",allow_pickle=False) as x:F=dict(x)
w=json.loads((O/"warming_windows.json").read_text())["windows"]
sc=pd.concat([pd.read_csv(p) for p in sys.argv[3:5]]).drop_duplicates("model").set_index("model").loc[model,["sst","sss"]].to_numpy(float)
assert np.all(sc>0)
tiles=[146398,147097,147099,147788,147789,147799,147800,148488,148500,149898,150601,151299,151999,154101,154801,154802,154803,155501,155502,156202,156203,156895,156896,156902,156903,157601,158301,158302,159697,159702,160398,160402,160403,161103,161104,161804,161805,167409]
with zipfile.ZipFile("frame.zip") as z:f=pd.read_csv(z.open("opportunity_tiles.csv")).query("band_km==5 and tile in @tiles")
assert len(f)==38 and f.block.nunique()==4
depth=a["depth_m"];j=int(np.argmin(abs(depth-30)));assert abs(depth[j]-30)<=10
wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in ("historical","ssp245","ssp585")]);wet&=wet[:,0,None]
_,first,iv=np.unique(a["native_index"],return_index=True,return_inverse=True)
for ar in [a["historical"],*F.values()]:np.testing.assert_array_equal(ar,ar[:,first[iv]])
W=wet[first];H=a["historical"][:,first];G=Geod(ellps="WGS84")
rows=[]
for t in f.itertuples():
    d=G.inv(np.full(len(iv),t.lon),np.full(len(iv),t.lat),a["lon"],a["lat"])[2]/1000
    q0=np.flatnonzero((d>2)&(d<=100));c0=np.flatnonzero((d>2)&(d<=1000))
    q=q0[wet[q0,j]];c=c0[wet[c0,j]]
    old_support=len(q)>=5 and len(c)>=20 and len(q)>=.8*len(q0) and len(c)>=.8*len(c0)
    if old_support:
        qs,counts=np.unique(iv[q],return_counts=True);weight=counts/len(q)
        cells={r:np.unique(iv[c[d[c]<=r]]) for r in (100,125,300,1000)}
        old_support=len(cells[100])>0
    for p in w:
        s=p["start"];common=dict(model=model,scenario=scenario,tile=t.tile,block=t.block,depth_ref_m=depth[j],**p)
        if s is None:rows.append(dict(**common,status="WARMING_NOT_REACHED"));continue
        if not old_support:rows.append(dict(**common,status="ORIGINAL_SUPPORT_HOLD"));continue
        Y=F[str(s)][:,first]
        # Fixed reference and all old candidate nodes within each target domain; missing is not absence.
        cs=cells[1000]
        if not np.isfinite(Y[:,cs][:,W[cs]]).all():
            rows.append(dict(**common,status="NEW_DATA_SUPPORT_HOLD"));continue
        for method,tol in [("SD1",sc),("SD0.5",sc*.5),("SD2",sc*2),("absolute",np.array([.25,.1]))]:
            vals=[]
            for month in range(3):
                x=H[month,qs,j]
                def match(radius,cap):
                    cs=cells[radius]; y=Y[month,cs]
                    if cap=="same": cand=y[:,j]
                    else:cand=y[W[cs]&(depth<=cap)[None,:]]
                    assert len(cand)>0
                    return cKDTree(cand/tol).query(x/tol,p=np.inf)[0]<=1+1e-10
                b=match(100,"same");z25=match(100,depth[j]*1.25);r25=match(125,"same");z50=match(100,50);z100=match(100,100);r300=match(300,"same");capref=match(100,depth[j]);capradius=match(125,depth[j])
                assert all(np.all(~b|v) for v in (z25,r25,z50,z100,r300))
                assert np.all(~capref|z25) and np.all(~capref|capradius)
                vals.append([float(weight@~v) for v in (b,z25,r25,z50,z100,r300,capref,capradius)])
            los=np.mean(vals,axis=0);b=los[0]
            row=dict(**common,status="SCORED",method=method,q=len(q),candidate100=len(cells[100]),candidate125=len(cells[125]),baseline_loss=b)
            for n,l in zip(("depth25","radius25","depth50","depth100","radius300"),los[1:6]):
                row["residual_"+n]=l;row["recovered_"+n]=b-l;row["conditional_"+n]=(b-l)/b if b>0 else np.nan
            row["capref_loss"]=los[6];row["capref_depth25_recovered"]=los[6]-los[1];row["capref_radius25_recovered"]=los[6]-los[7];row["capref_residual_depth25"]=los[1];row["capref_residual_radius25"]=los[7]
            rows.append(row)
D=pd.DataFrame(rows);D.to_csv(O/"tile_recovery.csv",index=False)
S=D.query("status=='SCORED'")
if len(S):
    cols=[c for c in S.columns if c=="baseline_loss" or c.startswith(("residual_","recovered_","capref_"))]
    A=S.groupby(["model","scenario","label","start","end","warming","method"],as_index=False).agg(**{c:(c,"mean") for c in cols},tiles=("tile","nunique"))
    for n in ("depth25","radius25","depth50","depth100","radius300"):A["conditional_"+n]=A["recovered_"+n]/A["baseline_loss"].replace(0,np.nan)
    A.to_csv(O/"model_recovery.csv",index=False)
print(D.status.value_counts().to_string())
