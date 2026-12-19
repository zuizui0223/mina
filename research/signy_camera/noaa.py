"""Independent video check, Cape Shirreff. Hinke et al. (2021), doi:10.25921/jzzg-wk59."""
import csv, hashlib, io, json, statistics, subprocess
from collections import Counter, defaultdict
from pathlib import Path

BASE = "https://www.ncei.noaa.gov/data/oceans/archive/arc0183/0239297/1.1/data/0-data/RawDive_AnnotatedDive_KrillLength_CSVs/"
SHA = {
    "Annotated_OBS1_Female.csv": "329b87b36912f1b322ab8aa076bbeff86db53f8ce15f759bff54f55b3b9feeaa",
    "Annotated_OBS1_Male.csv": "ceca34f1ae7cefebb3b15e02fee409af8d23ceb07f9ba71c3ac478b1ec39479c",
    "Annotated_OBS2_Female.csv": "23663bedd9798d39a0e2be1e0ed11634a64c3f65c6de41b5bb027acbbaadca40",
    "Annotated_OBS2_Male.csv": "d78a43551f541339b4f562a7974aaf7d8c2f2d0169a7a51aa68af8a9e221110d",
    "Annotated_OBS3_Female.csv": "8911ad2410ad04c7bd1d539a007645a5e30918253ae7287cc95b0a3a559c8208",
    "Annotated_OBS3_Male.csv": "b8ee4e6fcc7754c2b1d71ed18bb69cc5d3b69868d9bcd446506583d0f94f0ab9",
    "Annotated_OBS4_Female.csv": "0c466684ae48f4fd9bd82ae756d9add0f3cc8354a485b5909a433ed16f7423fc",
    "Annotated_OBS4_Male.csv": "8c6217a845c3e1c2fd4fccae78884f1a1c7fe205394be84b27c6f17e24c5b641",
    "Annotated_OBS5_Female.csv": "e874398113a1211228d2c827544d91641b9120adaa5e36b457b35ec9b75ef688",
    "Annotated_OBS5_Male.csv": "dc0de9ed2b338fd167a0dc0b0ebe46523736576a1b2d51c6b5eddcf9b17fc81e",
    "Raw_TDR_Female.csv": "9dd7c3a6abc99300ef03728403617ae991c43575ff5daab99b231d4bec38603e",
    "Raw_TDR_Male.csv": "ca42c2606bd1cb9ef259e4d2d370d2086ec9970e099689fc5b4639e057dc5adf"
}


def fetch(name):
    data = subprocess.check_output(['curl', '-fsSL', '--retry', '3', '--max-time', '80', BASE + name])
    if hashlib.sha256(data).hexdigest() != SHA[name]:
        raise ValueError(name)
    return csv.reader(io.StringIO(data.decode('utf-8-sig', errors='replace')))


out = {}
for sex in ['Female', 'Male']:
    raw = fetch(f'Raw_TDR_{sex}.csv')
    for line in raw:
        if line and 'Rec #' in line[0]:
            break
    pressure = [float(r[3]) for r in raw if len(r) >= 6 and r[5].strip() == '1']
    zero = statistics.median(pressure)
    print(sex, 'raw median', zero)
    records = []
    for i in range(1, 6):
        reader = fetch(f'Annotated_OBS{i}_{sex}.csv')
        next(reader)
        rows = [(r[1].strip(), float(r[2]), r[3].strip().lower()) for r in reader if len(r)>=4 and r[2].strip() not in ("","NA")]
        print(sex,i,len(rows),min(x[1] for x in rows),max(x[1] for x in rows),
              Counter(a for t,d,a in rows if 'krill' in a),sum(40<=d<50 and a=='krill' for t,d,a in rows))
        records.append(rows)
    ref = records[0]
    # Never sum observer annotations as separate events.
    assert all([d for t,d,a in rows] == [d for t,d,a in ref] for rows in records)
    peak = max(d for t,d,a in ref)
    out[sex] = dict(valid_depth_rows=len(ref), max_reported_m=peak,
                    max_after_median_offset=round(peak-zero, 3),
                    reported_band_rows=sum(40<=d<50 for t,d,a in ref),
                    adjusted_band_rows=sum(40<=d-zero<50 for t,d,a in ref))
    assert peak < 40 and peak-zero < 40
    out[sex]['inference'] = 'no video coverage at target depth'
print(json.dumps(out, indent=2))
Path('noaa.json').write_text(json.dumps(out, indent=2)+'\n')
