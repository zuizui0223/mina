"""Check each trip against the published GDR light-location date intervals."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from fetch_dives import CsvRanges,list_public,roster


def loc_key(row):
    # The publisher sorts the unpadded ID lexically within a season.
    return int(row[1]),row[0].decode(),int(row[-1])


def audit_group(item,url,cache):
    (season,tag),g=item
    save=cache/f"gdr_light_textid_{season}_{tag}.csv"
    if not save.exists():
        reader=CsvRanges(url)
        # Runs 500..999 are 500 simulated positions for each observed twilight interval.
        # Use the first full realization, keeping the original time interval and flags.
        lo,_=reader.near((season,str(tag),500),loc_key)
        _,hi=reader.near((season,str(tag),501),loc_key)
        d=reader.slice(max(0,lo-4000),min(reader.size-1,hi+4000))
        first,last=d.iloc[0],d.iloc[-1]
        if (lo>4000 and (first.season,str(first.bird_fn),first.run)>(season,str(tag),500)) or (
                hi+4000<reader.size-1 and (last.season,str(last.bird_fn),last.run)<(season,str(tag),501)):
            raise ValueError("Unbracketed light locations for "+str(tag))
        d=d.loc[d.season.eq(season)&d.bird_fn.eq(tag)&d.run.eq(500)].copy()
        d.to_csv(save,index=False)
    d=pd.read_csv(save,parse_dates=["time1","time2"])
    for c in ("time1","time2"):
        if not d.empty:d[c]=d[c].dt.tz_localize(None)
    # Interpolated twilight intervals are reported separately.
    direct=d.loc[~d.inserted.astype(bool)] if len(d) else d
    out=[]
    for r in g.itertuples():
        k=direct[direct.time1.lt(r.return_utc)&direct.time2.gt(r.gate_utc)] if len(direct) else direct
        x=d[d.time1.lt(r.return_utc)&d.time2.gt(r.gate_utc)] if len(d) else d
        out.append(dict(bird=r.bird,season=season,file_id=r.file_id,gate_utc=r.gate_utc,
                        gdr_tag=tag,twilight_intervals=len(d),direct_intervals=len(direct),
                        first_light_interval=d.time1.min(),last_light_interval=d.time2.max(),
                        overlapping_intervals=len(x),noninterpolated_overlap=len(k)))
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    url=next(f["url"] for f in list_public("Schmidt_etal_2023_PNAS/data")
             if f["key"].endswith("gdr_locs_final_500_all_yr_v2021-06-03.csv"))
    d=roster()
    d["tag"]=d.file_id.str[:9].astype(int)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows=[r for chunk in pool.map(lambda item:audit_group(item,url,a.cache),d.groupby(["season","tag"])) for r in chunk]
    pd.DataFrame(rows).to_csv(a.output,index=False)
