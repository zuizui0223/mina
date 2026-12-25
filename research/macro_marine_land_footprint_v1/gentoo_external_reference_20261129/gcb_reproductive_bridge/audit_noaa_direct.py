"""Use provider-published standalone CSVs rather than expecting a TAR/XLSX."""
import csv,io,json,hashlib,sys
from pathlib import Path
from audit_reproductive_sources import get, inspect_table
ROOT="https://www.ncei.noaa.gov/data/oceans/archive/arc0118/0171619/1.1/data/1-data/"
PINS={"repro%20v1-1-DATA.csv":"246ad86b50a1acd896b9e33dc7a70b08e429642ae16d44bee41957a395575ed1","validation%20v1-1-DATA.csv":"cc0a67eb0b493829b2557c346d5afc336fed913c292e49d37b19eb57d2d117b5"}
def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    tables={};support={};receipts={}
    for n,h in PINS.items():
        raw,receipt=get(ROOT+n)
        assert raw is not None and hashlib.sha256(raw).hexdigest()==h,n
        t,d=inspect_table(n,csv.reader(io.StringIO(raw.decode("utf-8-sig",errors="strict"))))
        tables[n]=t;support[n]=d;receipts[n]=receipt
        print("TABLE",json.dumps(t))
    for n,d in support.items():
        print("KEYS",n,json.dumps([dict(rookery=x["rookery"],species=x["species"],year=x["season_start"],rows=x["rows"],nests=x["unique_nest_keys"],cameras=x["cameras"],colonies=x["colonies"],date_min=x["date_min"],date_max=x["date_max"]) for x in d]))
    r=support[next(n for n in PINS if n.startswith("repro"))]
    v=support[next(n for n in PINS if n.startswith("validation"))]
    rk={(x["rookery"],x["species"],x["season_start"]) for x in r}
    vk={(x["rookery"],x["species"],x["season_start"]) for x in v}
    from collections import defaultdict
    years=defaultdict(set)
    for site,sp,y in rk:years[(site,sp)].add(y)
    repeated=[(site,sp,sorted(yy)) for (site,sp),yy in years.items() if len(yy)>=2]
    res={"status":"SOURCE_SUPPORT_ONLY","effects_computed":False,"receipts":receipts,"tables":tables,"repro_site_species_seasons":len(rk),"validation_site_species_seasons":len(vk),"shared_rookery_species_seasons":sorted(rk&vk),"repeated_repro_site_species":repeated,"support":support,"limit":"No geographic block or reproductive-stage completeness claim. Validation is same photographed nests, not an independent source."}
    print("RESULT",json.dumps({k:res[k] for k in ("status","repro_site_species_seasons","validation_site_species_seasons","shared_rookery_species_seasons","repeated_repro_site_species")}))
    (out/"result.json").write_text(json.dumps(res,indent=2))
if __name__=="__main__":main()
