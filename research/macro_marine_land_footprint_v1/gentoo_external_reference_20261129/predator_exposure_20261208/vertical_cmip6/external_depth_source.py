"""Source-gated independent BAS pressure-depth envelope validation. Raw files stay in runner."""
import sys,json,hashlib,zipfile,urllib.request,traceback,re
from pathlib import Path
import numpy as np
import pandas as pd
O=Path("external_depth");O.mkdir(exist_ok=True)
SP=sys.argv[1]
IDS={"ADPE":"bf62d713-93e5-487f-acba-1ec2da35c7e1","GEPE":"ff0cbcb7-bdad-4d03-bdf2-a54c54d67d9f","CHPE":"da13e049-be2b-4345-bbdd-ab960cb24731"}
PINS={"ADPE":"1213b1fa4f750545d3499738c74583fbcabfaf3a6658909e250edece954a408f"}
URL="https://ramadda.data.bas.ac.uk/repository/entry/show?entryid="+IDS[SP]+"&output=zip.tree"
P=Path("source.zip");R={"species":SP,"doi":"10.5285/"+IDS[SP],"url":URL,"licence":"OGL v3"};H=hashlib.sha256()
def depth(p,lat=-60.7):
    x=np.sin(np.deg2rad(lat))**2
    g=9.780318*(1+(5.2788e-3+2.36e-5*x)*x)+1.092e-6*p
    return (((-1.82e-15*p+2.279e-10)*p-2.2512e-5)*p+9.72659)*p/g
def events(z,tt,cad,threshold):
    ok=np.isfinite(z)&(z>threshold)
    breaks=np.r_[True,np.diff(tt)>2.5*cad]
    start=np.flatnonzero(ok&(breaks|~np.r_[False,ok[:-1]]))
    end=np.flatnonzero(ok&(np.r_[breaks[1:],True]|~np.r_[ok[1:],False]))
    assert len(start)==len(end) and (end>=start).all()
    vals=[]
    for a,b in zip(start,end):
        # Require observed surface-side boundaries on both sides without a data gap.
        if a==0 or b==len(z)-1 or breaks[a] or breaks[b+1]:continue
        if not (np.isfinite(z[a-1]) and np.isfinite(z[b+1]) and z[a-1]<=threshold and z[b+1]<=threshold):continue
        v=np.max(z[a:b+1])
        if v>5:vals.append(v)
    return np.array(vals)
def add(rows,base,kind,window,threshold,vals):
    if len(vals)<20:return
    qs=np.quantile(vals,[.9,.95,.99],method="linear")
    for q,c in zip([.9,.95,.99],qs):
        rows.append(dict(**base,kind=kind,window_min=window,boundary_m=threshold,n=len(vals),quantile=q,cap=float(c),cap100=float(min(c,100))))
rows=[];support=[]
try:
    with urllib.request.urlopen(urllib.request.Request(URL,headers={"User-Agent":"mina research source audit"}),timeout=120) as resp,P.open("wb") as f:
        n=0
        while True:
            buf=resp.read(1024*1024)
            if not buf:break
            n+=len(buf)
            if n>1000000000:raise ValueError("source exceeds 1GB compressed gate")
            f.write(buf);H.update(buf)
        R.update(final_url=resp.url,bytes=n,sha256=H.hexdigest())
    if SP in PINS:assert H.hexdigest()==PINS[SP],("source version mismatch",H.hexdigest())
    with zipfile.ZipFile(P) as z:
        members=[x for x in z.infolist() if x.filename.lower().endswith("_tdr.csv")]
        assert members and sum(x.file_size for x in members)<=15000000000
        meta_members=[n for n in z.namelist() if Path(n).name.lower().endswith("metadata.csv")]
        assert len(meta_members)==1,meta_members
        meta=pd.read_csv(z.open(meta_members[0]),dtype=str,encoding="utf-8-sig")
        meta.columns=meta.columns.str.strip()
        assert "Dep_ID" in meta and meta.Dep_ID.is_unique,meta.columns.tolist()
        meta=meta.set_index("Dep_ID")
        stems=[Path(x.filename).name.split("_")[0] for x in members]
        assert len(set(stems))==len(stems)
        R.update(pressure_files=len(members),metadata_rows=len(meta),metadata_columns=meta.columns.tolist(),metadata_sha256=hashlib.sha256(z.read(meta_members[0])).hexdigest())
        for i,member in enumerate(sorted(members,key=lambda x:x.filename)):
            dep=Path(member.filename).name.split("_")[0]
            site=dep[:2]
            base=dict(species=SP,site=site,anon=i+1)
            status=dict(**base,status="HOLD")
            try:
                assert dep in meta.index and site in ["SI","MI","PI","LI"]
                assert dep[2]=={"ADPE":"A","GEPE":"G","CHPE":"C"}[SP]
                m=meta.loc[dep]
                # All unique deployment files; metadata labels retained verbatim.
                base["stage"]=str(m.get("Stage [a]","unknown"))
                payload=z.read(member);status["file_sha256"]=hashlib.sha256(payload).hexdigest()
                a=pd.read_csv(__import__("io").BytesIO(payload),usecols=lambda c:c.strip() in ["DateTime","Pressure [dBars]"])
                a.columns=a.columns.str.strip()
                assert set(a)=={"DateTime","Pressure [dBars]"},list(a.columns)
                t=pd.to_datetime(a.DateTime,format="mixed",errors="coerce")
                p=pd.to_numeric(a["Pressure [dBars]"],errors="coerce").to_numpy(float)
                status.update(rows=len(p),bad_time=int(t.isna().sum()),bad_pressure=int((~np.isfinite(p)).sum()))
                good=t.notna().to_numpy()&np.isfinite(p)
                assert good.sum()>=20
                t=pd.DatetimeIndex(t[good]);p=p[good]
                tt=t.to_numpy(dtype="datetime64[s]").astype("int64")
                dt=np.diff(tt);assert (dt>0).all(),"nonmonotone/duplicate timestamp"
                cad=float(np.median(dt));assert cad>0 and cad<=10,"cadence gate"
                # Compute baseline on all times before subsetting DJF.
                minute=pd.Series(p,index=t).resample("min").min()
                djf=np.isin(t.month,[12,1,2]);season=int(t[0].year-(t[0].month<7))
                base["season"]=season
                status.update(season=season,stage=base["stage"],cadence_s=cad,regular_fraction=float(np.mean(dt==cad)),max_gap_s=int(dt.max()),start=str(t[0]),end=str(t[-1]))
                for win in [31,61,121]:
                    floor=minute.rolling(win,center=True,min_periods=1).quantile(.10).reindex(t.floor("min")).to_numpy()
                    v=depth(np.maximum(p-floor,0))
                    x=v[djf&(v>5)]
                    add(rows,base,"time_samples",win,0,x)
                    if win==61:
                        if len(x)>=20:
                            # Weight by measured cadence; clip gaps instead of attributing unobserved time.
                            w=np.minimum(np.r_[dt,cad],2.5*cad)[djf&(v>5)]
                            order=np.argsort(x);xx=x[order];ww=w[order];cum=np.cumsum(ww)/ww.sum()
                            for q in [.9,.95,.99]:
                                c=float(xx[np.searchsorted(cum,q)])
                                rows.append(dict(**base,kind="duration_weighted",window_min=win,boundary_m=0,n=len(x),quantile=q,cap=c,cap100=min(c,100)))
                        status["eligible_samples"]=len(x)
                    zz=np.where(djf,v,np.nan)
                    for bound in ([1,2] if win==61 else [1]):
                        ev=events(zz,tt,cad,bound)
                        add(rows,base,"dive_max",win,bound,ev)
                        if win==61 and bound==1:status["eligible_dives"]=len(ev)
                status["status"]="SCORED" if status.get("eligible_samples",0)>=20 else "SUPPORT_HOLD"
            except Exception as e:status.update(error=repr(e))
            support.append(status)
            if (i+1)%10==0:print(SP,i+1,len(members),flush=True)
        R.update(status="EXECUTED",processed=len(support),scored=sum(x["status"]=="SCORED" for x in support),result_rows=len(rows))
except Exception as e:
    R.update(status="SOURCE_HOLD",error=repr(e),traceback=traceback.format_exc())
finally:
    pd.DataFrame(rows).to_csv(O/"envelopes.csv",index=False)
    pd.DataFrame(support).to_csv(O/"support.csv",index=False)
    (O/"receipt.json").write_text(json.dumps(R,indent=2))
    print(json.dumps(R),flush=True)
    if P.exists():P.unlink()
