"""Post hoc check of January SIC on the unchanged December 2-100 km support."""
import argparse
import io
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

from build_climate import GEOD, SITES, fetch, sha

def read_ice(blob):
    with h5py.File(io.BytesIO(blob),"r") as f:
        k,q=f["ice_conc"],f["status_flag"]
        raw=k[0].ravel();flags=q[0].ravel()
        sic=raw.astype(float)*np.ravel(k.attrs["scale_factor"])[0]/100
        good=(raw!=np.ravel(k.attrs["_FillValue"])[0])&(flags!=np.ravel(q.attrs["_FillValue"])[0])&((flags&3)==0)&(sic>=0)&(sic<=1)
        return f["lat"][:].ravel(),f["lon"][:].ravel(),good,sic

def run(scratch,out):
    panel=pd.read_csv(out/"survey_seasons.csv")
    registered=json.loads((out/"physical_support.json").read_text())["grids"]
    with zipfile.ZipFile(scratch/"stage13.zip") as z:
        receipt=json.loads(z.read("receipt.json"))["source_receipt"]
    dec={}
    for f in receipt["files"]:
        path=scratch/f["url"].split("/")[-1]; blob=path.read_bytes(); assert sha(blob)==f["sha256"]
        lat,lon,good,sic=read_ice(blob);dec[int(path.name[-9:-5])]=(good,sic)
    union=np.logical_or.reduce([g for g,v in dec.values()])
    masks={}
    for origin,(la,lo) in SITES.items():
        d=GEOD.inv(np.full(len(lat),lo),np.full(len(lat),la),lon,lat)[2]/1000
        mask=union&(d>2)&(d<=100)
        r=registered[origin]["100"]
        assert r["n_common"]==r["n_union"]==mask.sum()
        masks[origin]=mask
    def january(yr):
        rec=next(r for r in receipt["files"] if f"/{yr}/" in r["url"])
        url=rec["url"].replace(f"/{yr}/",f"/{yr+1}/").replace(f"{yr}12.nc",f"{yr+1}01.nc")
        blob=fetch(url,scratch/url.split("/")[-1]);a,b,g,v=read_ice(blob)
        assert sha(np.ascontiguousarray(np.column_stack([a,b])).tobytes())==receipt["grid_sha256"]
        with h5py.File(io.BytesIO(blob),"r") as f:
            date=pd.Timestamp("1978-01-01")+pd.to_timedelta(float(f["time"][0]),unit="s")
            assert date.year==yr+1 and date.month==1
        return yr,(g,v),dict(url=url,sha256=sha(blob))
    with ThreadPoolExecutor(6) as pool:
        months=list(pool.map(january,sorted(set(panel.year))))
    byyear={yr:pair for yr,pair,rec in months}
    rows=[]
    for r in panel.itertuples():
        m=masks[r.site];g,v=byyear[r.year]
        assert dec[r.year][0][m].all() and np.isclose(dec[r.year][1][m].mean(),r.local_sic)
        n=int((g&m).sum())
        rows.append(dict(program=r.program,year=r.year,local_cells=int(m.sum()),january_valid_cells=n,
                         december_sic_pct=100*r.local_sic,january_sic_pct=100*v[m].mean() if n==m.sum() else np.nan))
    pd.DataFrame(rows).to_csv(out/"january_check.csv",index=False)
    (out/"january_sources.json").write_text(json.dumps([r for yr,pair,r in months],indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("scratch","out"):p.add_argument(n,type=Path)
    a=p.parse_args();run(a.scratch,a.out)
