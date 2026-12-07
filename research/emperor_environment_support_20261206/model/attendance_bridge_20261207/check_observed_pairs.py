"""Cross-check both endpoints of the observation schedule against the pinned source Excel rows."""
import hashlib
import io
import json
import subprocess
import sys
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

BASE = "e3c3c7793ec7d11e360c9439298594ecb6d77f15:research/emperor_environment_support_20261206/"

def main():
    repo,out = map(Path,sys.argv[1:])
    def get(path):
        return subprocess.check_output(["git","-C",str(repo),"show",BASE+path])
    roster = pd.read_csv(io.BytesIO(get("model/design/final_roster.csv")))
    schedule = pd.read_csv(io.BytesIO(get("observation_support/colony_year_observation_support.csv")))
    flags = pd.read_csv(io.BytesIO(get("observation_support/record_inclusion_audit.csv")),low_memory=False)
    manifest=json.loads(get("observation_support/input_manifest.json"))
    selected=flags[flags.retained_source_exact & flags.site_id.isin(roster.site_id)]
    totals={}
    checked=Counter()
    for rec in manifest["inputs"]:
        if not rec["filename"].endswith(".xlsx"):
            continue
        url="https://raw.githubusercontent.com/"+manifest["source_repository"]+"/"+manifest["source_commit"]+"/"+rec["repo_path"]
        with urllib.request.urlopen(url,timeout=30) as response:
            raw=response.read()
        assert hashlib.sha256(raw).hexdigest()==rec["sha256"]
        book=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
        cells=iter(book.worksheets[0].values)
        header=next(cells)
        rows={i:dict(zip(header,r)) for i,r in enumerate(cells,2)}
        aerial="aerial" in rec["filename"]
        kind="aerial" if aerial else "satellite"
        subset=selected[selected.source==kind]
        assert subset.source_excel_row.is_unique
        for row in subset.itertuples():
            source=rows[row.source_excel_row]
            assert source["site_id"]==row.site_id
            year,month,day=[int(source[x if aerial else "img_"+x]) for x in ("year","month","day")]
            assert (year,month,day)==(row.year,row.month,row.day)
            val=float(source["penguin_count" if aerial else "area_m2"])
            assert np.isfinite(val) and val>=0
            checked[row.site_id,year,kind]+=1
        totals[kind]=len(subset)
        book.close()
    schedule=schedule[schedule.site_id.isin(roster.site_id)].copy()
    assert len(schedule)==270 and totals==dict(aerial=111,satellite=272)
    for row in schedule.itertuples():
        a,s=[checked[row.site_id,row.year,k] for k in ("aerial","satellite")]
        assert (a,s,int(a+s>0))==(row.n_aerial_surveys,row.n_satellite_surveys,row.observed)
    observed=set(map(tuple,schedule.loc[schedule.observed==1,["site_id","year"]].to_numpy()))
    pairs=sum((s,y+1) in observed for s,y in observed)
    assert pairs==roster.adjacent_observed_pairs.sum()
    receipt=dict(source=manifest["source_repository"],version=manifest["source_commit"],original_rows_verified=totals,
                 observed_site_years=len(observed),adjacent_observed_site_years=int(pairs),
                 checked_keys=["source Excel row","site","year","month","day","finite nonnegative measurement"],
                 annual_schedule_matches_original_records=True)
    out.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(receipt)

if __name__=="__main__":
    main()
