"""Extract a bounded, boundary-checked slice of the publisher's 7.8-GB dive table per logger."""
import argparse
import concurrent.futures
import io
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
base = HERE.parents[1]
ENTRY = base/"first_entry"/"external"
if not ENTRY.is_dir():
    ENTRY = base/"adelie_entry_20261207"/"external"
sys.path.insert(0,str(ENTRY))
from crozier_gate import http,list_public


def roster():
    blocks=[]
    for path in ENTRY.glob("crozier_pressure*.csv"):
        d=pd.read_csv(path,parse_dates=["gate_utc","return_field"])
        d=d.loc[d.chick_supported & d.gate_clock_utc_offset_h.eq(13) & d.status_2.eq("detected")].copy()
        d["season"]=d.gate_utc.dt.year-d.gate_utc.dt.month.le(6)
        d["return_utc"]=d.return_field-pd.Timedelta(hours=13)
        d["file_id"]=d.raw_file.str.removesuffix(".txt")
        blocks.append(d)
    d=pd.concat(blocks,ignore_index=True)
    if len(d)!=109 or d.duplicated(["bird","gate_utc"]).any():
        raise ValueError("Prior cohort differs from the 109 unique eligible trips")
    return d


class CsvRanges:
    def __init__(self,url):
        self.url=url
        self.http=http()
        head=self.http.get(url,headers={"Range":"bytes=0-4095"},timeout=50)
        head.raise_for_status()
        self.size=int(head.headers["Content-Range"].split("/")[-1])
        self.header=head.content.split(b"\n")[0].strip()

    def fetch(self,start,end):
        response=self.http.get(self.url,headers={"Range":f"bytes={start}-{min(self.size-1,end)}"},timeout=120)
        response.raise_for_status()
        if response.status_code!=206 or not response.headers["Content-Range"].startswith(f"bytes {start}-"):
            raise ValueError("Unverified byte-range response")
        return response.content

    def near(self,key,reader):
        left,right=0,self.size
        while right-left>100_000:
            mid=(left+right)//2
            row=self.fetch(mid,mid+3500).split(b"\n")[1].strip().split(b",")
            if reader(row)<key:
                left=mid
            else:
                right=mid
        return left,right

    def slice(self,lo,hi):
        data=self.fetch(lo,hi)
        start=data.find(b"\n")+1
        end=data.rfind(b"\n")
        return pd.read_csv(io.BytesIO(self.header+b"\n"+data[start:end]),low_memory=False)


def dive_key(row):
    return (int(row[-1]),row[-5].decode(),row[1].decode())


def extract(item,url,cache):
    f,g=item
    sea=int(g.season.iloc[0])
    start=(g.gate_utc.min()-pd.Timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end=(g.return_utc.max()+pd.Timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    path=cache/(f+"_published_dives.csv.gz")
    if path.exists(): return
    reader=CsvRanges(url)
    lo,_=reader.near((sea,f,start),dive_key)
    _,hi=reader.near((sea,f,end),dive_key)
    if hi-lo>60_000_000: raise ValueError("Unexpectedly wide slice for "+f)
    if hi<lo: raise ValueError("Non-monotone file order")
    # Neighbouring files/dates bracketed on both ends prove that endpoint truncation
    # is not responsible for a trip's absent record in the recovered segment.
    d=reader.slice(max(0,lo-4000),min(reader.size-1,hi+4000))
    first,last=d.iloc[0],d.iloc[-1]
    def k(r):return (int(r.season),r.file_id,r.begdesc)
    if k(first)>(sea,f,start) or k(last)<(sea,f,end): raise ValueError("Unbracketed slice "+f)
    d=d.loc[d.file_id.eq(f)&d.season.eq(sea)&d.begdesc.between(start,end)]
    if not d.begdesc.is_monotonic_increasing: raise ValueError("Nonmonotone time within logger "+f)
    d.to_csv(path,index=False,compression="gzip")
    print(f,len(d),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    args=parser.parse_args()
    args.cache.mkdir(parents=True,exist_ok=True)
    files=list_public("Schmidt_etal_2023_PNAS/data")
    source=next(x for x in files if x["key"].endswith("diveStats_ds_all_filt.csv"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(lambda item:extract(item,source["url"],args.cache),roster().groupby("file_id")))
