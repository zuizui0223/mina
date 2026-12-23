"""Inventory existing evidence without exporting raw third-party data."""
import csv, hashlib, json, subprocess, sys
from pathlib import Path
root=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
base=root/'manuscript/GCB-02/support/v0.23'
idx=base/'TABLE_INDEX.csv'
rows=list(csv.DictReader(idx.open()))
missing=[]; records=[]
for row in rows:
    p=base/row['path']; rel=p.relative_to(root).as_posix()
    # Git object metadata and actual file hash; contents are not copied.
    if not p.is_file():missing.append(rel);continue
    blob=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD:'+rel],text=True).strip()
    records.append({**row,'repository_path':rel,'git_blob':blob,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'deposit_status':'author clearance required; do not auto-export'})
with (out/'INDEXED_EVIDENCE_INVENTORY.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['table','role','path','repository_path','git_blob','bytes','sha256','deposit_status']);w.writeheader();w.writerows(records)
paths=['research/signy_b2','research/signy_highres','research/signy_time_cost','research/signy_camera','research/palmer_vertical','research/signy_band','research/signy_band_results','research/crozier_ross_20261218/replay']
code=[]
for p in paths:
    files=subprocess.check_output(['git','-C',str(root),'ls-files','--',p],text=True).splitlines()
    code.append({'path':p,'tracked_files':len(files),'status':'present' if files else 'missing'})
summary={'indexed_rows':len(rows),'verified_rows':len(records),'missing':missing,'analysis_paths':code,'external_public_deposit':'not performed','license_status':'not assigned by automation'}
(out/'DEPOSIT_PREFLIGHT.json').write_text(json.dumps(summary,indent=2)+'\n')
# Source metadata only; no access or reuse rights inferred from public availability.
sources=[
('BAS Signy GPS/TDR','Ratcliffe et al. 2025c,d; Trathan et al. 2025a,b','OGL v3.0 indicated in manuscript; confirm dataset-specific attribution and terms','Link originals; author confirms derived-data release'),
('Palmer acoustic krill and ACROBAT','BCO-DMO 949922 and 916046','CC BY 4.0 as reported in manuscript','Attribute source; verify archive version and release scope'),
('Capture annotations','Oosthuizen et al. 2025; ChrisOosthuizen/PenguinWiggles, 54d3372','Source licence requires review','Link revision; no original files exported'),
('GLORYS12V1','10.5065/3NSD-QP06; GLOBAL_MULTIYEAR_PHY_001_030','Confirm GDEX/Copernicus specific terms','Link archive; record exact product/version'),
('CESM-HR','GDEX d651007, d651043, d651009','Confirm individual record terms','Link source fields, archive extraction code'),
('CMIP6','S6/S7 source inventories and 81 experiment citations','Check experiment-level licences and attribution','Use indexed references; source climate fields not bundled'),
('MAPPPD and RAATD','Oceanites 2026; AADC source referenced in manuscript; Zenodo record 3722948','Confirm constituent source obligations','Link sources; no raw records exported'),
('Cape Crozier','Ballard et al. 2025, 10.15784/601928','Check source licence/attribution','Link original data; confirm derived-data release'),
('Author-generated code and summaries','This repository; verified workflow artifacts','Author chooses code licence and confirms derivative permissions','Deposit approved code and derived tables with DOI')]
with (out/'SOURCE_CLEARANCE.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['source','reference','status_unverified_unless_noted','proposed_action']);w.writerows(sources)
print(json.dumps(summary,indent=2))
assert not missing,missing
assert all(x['tracked_files'] for x in code),code
