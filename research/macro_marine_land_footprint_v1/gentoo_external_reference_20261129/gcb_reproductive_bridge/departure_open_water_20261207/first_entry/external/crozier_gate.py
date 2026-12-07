"""Check recorded Crozier 2018/19 gates against one-second pressure in the public GDR files."""
import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from first_submergence import detect

CAT="https://xa1dj38zu1.execute-api.us-east-2.amazonaws.com/"
LINE=re.compile(rb"(\d\d/\d\d/\d{4});(\d\d:\d\d:\d\d);([^;\r\n]*);([\d.]+);[^\r\n]*[\r\n]")
def http():
    h=requests.Session()
    h.mount("https://",HTTPAdapter(max_retries=Retry(total=4,backoff_factor=.5,status_forcelist=[429,500,502,503,504])))
    return h

def list_public(directory):
    r=http().get(CAT,params={"path":"AllData/"+directory+"/"},timeout=40)
    r.raise_for_status()
    return r.json()["files"]

def gate_candidates(wb,files,season=2018):
    wb["gate_field"]=pd.to_datetime(wb.datetime1)
    wb=wb.sort_values(["avid","gate_field"]).copy()
    g=wb.groupby("avid")
    wb["previous_in"]=g.gate_field.shift()
    wb["next_in"]=g.gate_field.shift(-1)
    direction=g.direction
    valid=(wb.direction.eq("out") & direction.shift().eq("in") & direction.shift(-1).eq("in"))
    duration=(wb.next_in-wb.gate_field).dt.total_seconds()/3600
    window=wb.gate_field.between(f"{season}-12-21",f"{season+1}-01-15 23:59:59")
    return wb.loc[wb.avid.isin(files) & valid & duration.between(6,60) & window,["avid","gate_field","previous_in","next_in"]]

def ts(match):
    return pd.to_datetime((match[1]+b" "+match[2]).decode(),format="%d/%m/%Y %H:%M:%S")

class WindowReader:
    def __init__(self,file,cache):
        self.cache=cache
        self.key=file["key"].split("/")[-1]
        self.url=file["url"]
        self.h=http()
        header=self.fetch(0,6400)
        if not re.search(rb"UTC time set:\s*true",header) or b"mBar" not in header:
            raise ValueError("UTC or pressure units unverified: "+self.key)
        self.origin=ts(next(LINE.finditer(header)))
    def fetch(self,start,n):
        name=self.cache/f"{self.key}_{start}_{n}.bin"
        if not name.exists():
            r=self.h.get(self.url,headers={"Range":f"bytes={start}-{start+n-1}"},timeout=40)
            if r.status_code!=206 or not r.headers["Content-Range"].startswith(f"bytes {start}-"):
                raise ValueError("Expected range response for "+self.key)
            name.write_bytes(r.content)
        return name.read_bytes()
    def read(self,start,end):
        # Seek by the real timestamp at an estimated byte, then verify both ends.
        idx=max(0,int((start-self.origin).total_seconds()*33))
        for _ in range(14):
            probe=self.fetch(idx,4000)
            match=next(LINE.finditer(probe))
            delta=(start-ts(match)).total_seconds()
            if -120 <= delta < 600:
                break
            idx=max(0,idx+int((delta-120)*33))
        else:
            raise ValueError("Could not seek to requested date")
        idx=max(0,idx-6000)
        n=int(((end-start).total_seconds()+1200)*38)
        for _ in range(4):
            body=self.fetch(idx,n)
            # Trim fragments at both ends, and leave dates as text until one vectorized parse.
            rows=[(m[1]+b" "+m[2],m[4]) for m in LINE.finditer(body[body.find(b"\n")+1:])]
            values=pd.DataFrame(rows,columns=["dt","p"])
            values["time"]=pd.to_datetime(values.dt.str.decode("ascii"),format="%d/%m/%Y %H:%M:%S")
            if values.time.iloc[0]<=start and values.time.iloc[-1]>=end:
                values=values.loc[values.time.between(start,end)]
                return values.time.to_numpy("datetime64[s]").astype("int64"),values.p.astype(float).to_numpy()/100
            if values.time.iloc[0]>start: raise ValueError("Window starts too late")
            n*=2
        raise ValueError("Requested time interval did not fit in downloaded bytes")

def analyze_bird(item,cache):
    avid,gates,file=item
    reader=WindowReader(file,cache)
    result=[]
    for g in gates.itertuples():
        for offset in (13,12,0):
            gate=g.gate_field-pd.Timedelta(hours=offset)
            last=int(gate.timestamp()) if gate.tzinfo else int(gate.to_datetime64().astype("datetime64[s]").astype(int))
            endtime=min(g.next_in-pd.Timedelta(hours=offset),gate+pd.Timedelta(hours=12))
            # Independent clock diagnostic: pressure immediately before an outward crossing.
            start=gate-pd.Timedelta(minutes=13)
            t,pr=reader.read(start,endtime)
            before=(t>=last-720)&(t<=last)
            watch=pr[before]
            row=dict(bird=avid,gate_field=g.gate_field,previous_in_field=g.previous_in,
                     return_field=g.next_in,gate_clock_utc_offset_h=offset,gate_utc=gate,
                     raw_file=file["key"].split("/")[-1],records_before=len(watch),
                     max_baseline_dbar=watch.max() if len(watch) else np.nan,
                     duration_to_return_h=(g.next_in-g.gate_field).total_seconds()/3600)
            for threshold in (1,2,5):
                status,onset=detect(t,pr,last,last,t[-1],threshold)
                # Absolute atmosphere around 10 dbar. A flat high-pressure plateau cannot give a land baseline.
                if len(watch) and np.median(watch)>15: status,onset="baseline exceeds 15 dbar",None
                if g.gate_field-g.previous_in < pd.Timedelta(minutes=12): status,onset="residence under 12 min",None
                row[f"status_{threshold}"]=status
                if onset is not None:
                    row[f"mins_{threshold}"]=(onset-last)/60
            result.append(row)
    return result

def get_csv(directory,basename,cache):
    target=cache/basename
    if not target.exists():
        item=next(f for f in list_public(directory) if f["key"].endswith("/"+basename))
        response=http().get(item["url"],timeout=60)
        response.raise_for_status()
        target.write_bytes(response.content)
    return pd.read_csv(target,low_memory=False)

def sources(season,cache):
    year=str(season)[-2:]
    code=year+str(season+1)[-2:]
    wb=get_csv("wb/c","wbdata_"+code+"_pred_wts.csv",cache)
    meta=get_csv("Schmidt_etal_2023_PNAS/data","croz_royds_gdr_depl_all_v2021-08-27.csv",cache)
    meta=meta.loc[meta.season.eq(season)&meta.br_col.eq("CROZ")&meta.study.eq("WB")&meta.filename.notna()].copy()
    meta["chick_supported"]=meta.breeder.eq(1)&meta.success.eq(1)&meta.nucrec.ge(1)
    # The pre-2018 expansion targets individual breeders successful in the same season.
    if season<2018:
        meta=meta.loc[meta.chick_supported]
    available={Path(f["key"]).name:f for f in list_public("gdr_datashare/GDR_"+code)}
    meta=meta[meta.filename.isin(available)].copy()
    if meta.bird_id.duplicated().any() or meta.filename.duplicated().any():
        raise ValueError("Ambiguous individual or instrument in seasonal deployment register")
    aliases={}
    files={}
    for m in meta.itertuples():
        label=int(Path(m.filename).name.split("_")[0])
        if label!=m.bird_id and (pd.isna(m.bad_avid) or label!=m.bad_avid or label!=m.bird_fn):
            raise ValueError("Filename has no verified RFID cross-reference")
        for tag in {int(m.bird_id),label}:
            if aliases.setdefault(tag,int(m.bird_id))!=m.bird_id: raise ValueError("Conflicting RFID alias")
        files[int(m.bird_id)]=available[m.filename]
    wb["avid"]=wb.avid.map(aliases)
    wb=wb.loc[wb.avid.notna()].copy()
    wb["avid"]=wb.avid.astype(int)
    return wb,files,meta

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--season",type=int,choices=[2016,2017,2018],default=2018)
    a=parser.parse_args()
    a.cache.mkdir(exist_ok=True,parents=True)
    season=a.season
    suffix="" if season==2018 else f"_{str(season)[-2:]}{str(season+1)[-2:]}"
    wb,files,meta=sources(season,a.cache)
    gates=gate_candidates(wb,files,season)
    gates.to_csv(a.out/("crozier_gate_roster"+suffix+".csv"),index=False)
    items=[(avid,group,files[avid]) for avid,group in gates.groupby("avid")]
    records=[]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for output in pool.map(lambda item:analyze_bird(item,a.cache),items):
            records.extend(output)
            print("Audited",len(records),"clock-specific departures",flush=True)
    result=pd.DataFrame(records)
    n=len(result)
    result=result.merge(meta[["bird_id","filename","breeder","success","nucrec","chick_supported"]],
                        left_on=["bird","raw_file"],right_on=["bird_id","filename"],validate="many_to_one")
    if len(result)!=n: raise ValueError("Missing breeding record for bird and named instrument")
    result.drop(columns=["bird_id","filename"]).to_csv(a.out/("crozier_pressure"+suffix+".csv"),index=False,float_format="%.5f")
    print(result.groupby(["gate_clock_utc_offset_h","status_2"]).size())
