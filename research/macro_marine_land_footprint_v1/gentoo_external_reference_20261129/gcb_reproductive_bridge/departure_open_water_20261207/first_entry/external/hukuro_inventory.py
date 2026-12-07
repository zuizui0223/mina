"""Inspect the six public NIPR source workbooks; no observational rows are redistributed."""
import argparse
import hashlib
import io
from pathlib import Path

import pandas as pd
import requests

BASE = "https://ads.nipr.ac.jp/api/v1/metadata/A20200529-001/0.00"

def inventory(cache=None):
    if cache is not None:
        files=[(p.name,p.read_bytes()) for p in sorted(cache.glob("[1-6]_*.xlsx"))]
    else:
        listing=requests.get(BASE+"/directory/DATA",params={"sub_directory":"true"},timeout=60)
        listing.raise_for_status()
        files=[]
        for item in sorted(listing.json()[0]["children"],key=lambda x:x["path"]):
            response=requests.get(BASE+"/data/DATA",params={"path":item["path"]},timeout=60)
            response.raise_for_status()
            files.append((item["name"],response.content))
    if len(files)!=6:
        raise ValueError("Expected the six published workbooks")
    rows=[]
    for name,data_bytes in files:
        book=pd.ExcelFile(io.BytesIO(data_bytes))
        for sheet in book.sheet_names:
            data=pd.read_excel(book,sheet_name=sheet)
            rows.append(dict(file=name,sheet=sheet,rows=len(data),
                             columns=" | ".join(data.columns),
                             sha256=hashlib.sha256(data_bytes).hexdigest()))
    return pd.DataFrame(rows)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--cache",type=Path)
    args=parser.parse_args()
    inventory(args.cache).to_csv(args.output,index=False)
