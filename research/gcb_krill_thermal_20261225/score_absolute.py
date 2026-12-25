import os,sys,json,hashlib,zipfile,io,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd
from pyproj import Geod
R=Path(__file__).parent
C=Path("krill_cache");C.mkdir(exist_ok=True)
O=Path("krill_output");O.mkdir(exist_ok=True)
roster=json.loads((R/"artifact_roster.json").read_text())
assert len(roster)==39 and len({x["model"] for x in roster})==13
def fetch(row):
    p=C/(str(row["id"])+".zip")
    if not p.exists():
        with p.open("wb") as f:subprocess.run(["gh","api",f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/artifacts/{row['id']}/zip"],stdout=f,check=True)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==row["sha"],p
    return p
def arr(p,name):
    with zipfile.ZipFile(p) as z:
        n=[x for x in z.namelist() if Path(x).name==name];assert len(n)==1,(p,name)
        with np.load(io.BytesIO(z.read(n[0])),allow_pickle=False) as a:return dict(a)
def js(p,name):
    with zipfile.ZipFile(p) as z:
        n=[x for x in z.namelist() if Path(x).name==name];assert len(n)==1
        return json.loads(z.read(n[0]))
frame=fetch(dict(id=15169338322,sha="13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060"))
tiles=[146398,147097,147099,147788,147789,147799,147800,148488,148500,149898,150601,151299,151999,154101,154801,154802,154803,155501,155502,156202,156203,156895,156896,156902,156903,157601,158301,158302,159697,159702,160398,160402,160403,161103,161104,161804,161805,167409]
with zipfile.ZipFile(frame) as z:f=pd.read_csv(z.open("opportunity_tiles.csv")).query("band_km==5 and tile in @tiles")
assert len(f)==38 and f.block.nunique()==4
pins={x["id"]:{"id":x["id"],"sha":x["sha"]} for x in roster}
pins.update({x["baseline"]["id"]:x["baseline"] for x in roster})
with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(fetch,pins.values()))
def inter(a,wet,z,d):
    # a (month,cell,depth), wet (cell,depth)
    k=np.searchsorted(z,d)
    if k<len(z) and np.isclose(z[k],d):return np.where(wet[:,k],a[:,:,k],np.nan)
    if k==0 or k==len(z):return np.full(a.shape[:2],np.nan)
    v=(d-z[k-1])/(z[k]-z[k-1])
    return np.where(wet[:,k-1]&wet[:,k],a[:,:,k-1]*(1-v)+a[:,:,k]*v,np.nan)
def g(t,offset=0):return .0078*(t+offset)-.0101*(t+offset)**2
# Synthetic checks: same-depth equality, signs at warm and cold side, interpolation/no extrapolation.
assert g(1.0)>g(2.0) and g(-1.0)<g(0.0) and g(1)==g(1)
assert np.allclose(inter(np.array([[[1.,3.]]]),np.ones((1,2),bool),np.array([20.,40.]),30),2)
assert np.isnan(inter(np.array([[[1.,3.]]]),np.ones((1,2),bool),np.array([20.,40.]),50)).all()
# Multiple cells and months: guard against NumPy advanced-index axis reordering.
test=np.arange(3*5*2*2).reshape(3,5,2,2)
selected=np.take(test[...,0],[1,3,4],axis=1)
assert selected.shape==(3,3,2) and np.array_equal(selected[:,1,:],test[:,3,:,0])
assert inter(selected,np.ones((3,2),bool),np.array([20.,40.]),30).shape==(3,3)
G=Geod(ellps="WGS84");rows=[]
for case in roster:
    model,scenario=case["model"],case["scenario"]
    a=arr(fetch(case["baseline"]),"vertical_fields.npz")
    z=a["depth_m"];assert np.all(np.diff(z)>0)
    j=int(np.argmin(abs(z-30)));assert abs(z[j]-30)<=10
    wet=np.logical_and.reduce([np.isfinite(a[e]).all(axis=(0,3)) for e in ("historical","ssp245","ssp585")]);wet&=wet[:,0,None]
    _,first,iv=np.unique(a["native_index"],return_index=True,return_inverse=True)
    H=np.take(a["historical"][...,0],first,axis=1);W=wet[first]
    assert H.shape==(3,len(first),len(z)) and W.shape==(len(first),len(z))
    F=arr(fetch(case),"future_fields.npz");win=js(fetch(case),"warming_windows.json")["windows"]
    for A in [a["historical"],*F.values()]:np.testing.assert_array_equal(A,A[:,first[iv]])
    rec=js(fetch(case),"receipt.json");assert rec["model"]==model and rec["scenario"]==scenario
    queries=[]
    for t in f.itertuples():
        d=G.inv(np.full(len(iv),t.lon),np.full(len(iv),t.lat),a["lon"],a["lat"])[2]/1000
        q0=np.flatnonzero((d>2)&(d<=100));q=q0[wet[q0,j]]
        assert len(q)>=5 and len(q)>=.8*len(q0)
        qs,cnt=np.unique(iv[q],return_counts=True)
        queries.append((t,qs,np.broadcast_to(cnt[None,:],(3,len(qs))).astype(float)))
    for w in win:
        s=w["start"]
        if s is None:continue
        Y=np.take(F[str(s)][...,0],first,axis=1);assert Y.shape==H.shape
        assert np.nanmax(abs(Y))<50 and np.nanmax(abs(H))<50
        v={d:(inter(H,W,z,d),inter(Y,W,z,d)) for d in [30,45,75,100]}
        for t,qs,weight in queries:
            for target in [45,75,100]:
                h30,y30=v[30];hd,yd=v[target]
                h0,h1,y0,y1=[x[:,qs] for x in (h30,hd,y30,yd)]
                common=np.isfinite(h0)&np.isfinite(h1)&np.isfinite(y0)&np.isfinite(y1)
                base=dict(model=model,scenario=scenario,label=w["label"],warming=w["warming"],tile=t.tile,block=t.block,target=target,eligible_weight=float(weight.sum()),paired_weight=float(weight[common].sum()))
                if not common.any():
                    rows.append(dict(**base,status="NO_PAIRED_DEPTH"));continue
                def mean(x,mask=common):
                    return float(np.average(x[mask],weights=weight[mask])) if mask.any() else np.nan
                # Score thermal term on each monthly climatology before averaging.
                X=g(h1)-g(h0);D=g(y1)-g(y0)
                # Exact paired historical comparator and uniform warming diagnostic.
                abs30=g(y0)-g(h0);absdeep=g(y1)-g(h1);vs_old30=g(y1)-g(h0)
                uniform=g(h1+(y0-h0))-g(y0)
                np.testing.assert_allclose((absdeep-abs30)[common],(D-X)[common],atol=1e-14)
                np.testing.assert_allclose((vs_old30-abs30)[common],D[common],atol=1e-14)
                inrange=(h0>=.5)&(h0<=3)&(h1>=.5)&(h1<=3)&(y0>=.5)&(y0<=3)&(y1>=.5)&(y1<=3)&common
                row=dict(**base,status="SCORED",historical=mean(X),future=mean(D),change=mean(D-X),abs30=mean(abs30),absdeep=mean(absdeep),vs_old30=mean(vs_old30),uniform_change=mean(uniform-X),historical_temp30=mean(h0),historical_tempdeep=mean(h1),screen_vs_old30=mean(vs_old30,inrange),future_positive=mean(D>0),temp30=mean(y0),tempdeep=mean(y1),outside_screen=1-mean(inrange),screen_weight=float(weight[inrange].sum()),screen_future=mean(D,inrange),screen_change=mean(D-X,inrange),minus1=mean(g(y1,-1)-g(y0,-1)),plus1=mean(g(y1,1)-g(y0,1)),opt05_positive=mean(abs(y1-.5)<abs(y0-.5)),optm097_positive=mean(abs(y1+.97)<abs(y0+.97)),temp_min=float(min(y0[common].min(),y1[common].min())),temp_max=float(max(y0[common].max(),y1[common].max())))
                rows.append(row)
    print(model,scenario,"processed",flush=True)
D=pd.DataFrame(rows);D.to_csv(O/"tile_scores.csv",index=False)
keys=["model","scenario","label","target"]
metrics=["warming","historical","future","change","abs30","absdeep","vs_old30","uniform_change","historical_temp30","historical_tempdeep","screen_vs_old30","future_positive","temp30","tempdeep","outside_screen","screen_future","screen_change","minus1","plus1","opt05_positive","optm097_positive"]
A=D.groupby(keys,as_index=False).agg(**{k:(k,"mean") for k in metrics},tiles=("status",lambda s:(s=="SCORED").sum()),screen_tiles=("screen_weight",lambda s:(s>0).sum()),paired_weight=("paired_weight","sum"),eligible_weight=("eligible_weight","sum"),temp_min=("temp_min","min"),temp_max=("temp_max","max"))
A["coverage"]=A.paired_weight/A.eligible_weight
A.to_csv(O/"model_scores.csv",index=False)
# Main reporting uses only all-38-tile model cases; disclose excluded coverage per depth.
B=A.query("tiles==38").copy()
E=B.groupby(["scenario","label","target"],as_index=False).agg(**{k:(k,"mean") for k in metrics},models=("model","nunique"), positive_models=("future",lambda x:(x>0).sum()),min_effect=("future","min"),max_effect=("future","max"),coverage=("coverage","mean"),screen_models=("screen_future","count"),temp_min=("temp_min","min"),temp_max=("temp_max","max"))
E.to_csv(O/"ensemble_scores.csv",index=False)
print(E.query("label=='calendar_2081'").to_string(index=False))
