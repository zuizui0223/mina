"""Inventory existing evidence without exporting raw third-party data."""
import csv, hashlib, json, subprocess, sys
from pathlib import Path
root=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
base=root/'manuscript/GCB-02/support/v0.23'
idx=base/'TABLE_INDEX.csv'
rows=list(csv.DictReader(idx.open()))
# The original v0.23 README intentionally excludes all indexed data from
# the public snapshot. The private author-review ZIP was independently
# checked on 2026-12-23; cross-check the recorded row-level manifest here.
archive_dir=root/'manuscript/GCB-08/author_review'
private=list(csv.DictReader((archive_dir/'PRIVATE_ARCHIVE_INVENTORY.csv').open()))
meta=json.loads((archive_dir/'PRIVATE_ARCHIVE_VERIFICATION.json').read_text())
assert meta['manifest_verified_files']==409 and meta['manifest_mismatches']==0
assert meta['original_index_exact_match'] and meta['zip_crc_check']=='pass'
assert len(rows)==len(private)==meta['verified_rows']==71
assert not meta['missing'] and not meta['ambiguous']
assert [{k:r[k] for k in ('table','role','path')} for r in private]==rows
assert all(len(r['sha256'])==64 and int(r['bytes'])>0 for r in private)
import shutil
shutil.copy(archive_dir/'PRIVATE_ARCHIVE_INVENTORY.csv',out/'INDEXED_EVIDENCE_INVENTORY.csv')
shutil.copy(archive_dir/'PRIVATE_ARCHIVE_VERIFICATION.json',out/'PRIVATE_ARCHIVE_VERIFICATION.json')
paths=['research/signy_highres','research/signy_time_cost','research/signy_camera','research/palmer_vertical','research/signy_band','research/signy_band_results','research/crozier_ross_20261218/replay']
code=[]
for p in paths:
    files=subprocess.check_output(['git','-C',str(root),'ls-files','--',p],text=True).splitlines()
    code.append({'path':p,'tracked_files':len(files),'status':'present' if files else 'missing'})
b2={'path':'research/signy_b2','commit':'6456804f3d93c39d12f205d1c9fd1b585703e4f9','branch':'analysis/signy-b-coverage-20261220','status':'verified via repository pinned-revision read; not part of current branch','verified_files':[{"path":"research/signy_b2/simulate.py","blob":"58e1eef96183f4dedbbda836da82a6aa3c365876"},{"path":"research/signy_b2/DUAL_RESULTS.md","blob":"1b2506aabf1a6871c2ab50c3a512deff6d2cea77"},{"path":"research/signy_b2/report.json","blob":"4c57efb674d8c8797672ac8992732914ed455af1"},{"path":"research/signy_b2/verification.txt","blob":"e09c7c0efb4613500f9ef7b810431dc78ae3d8e0"}]}
summary={'indexed_rows':len(rows),'verified_rows_in_private_archive':len(private),'private_archive_crc_and_sha256':'verified locally 2026-12-23; Actions cross-checks recorded manifest against Git index, not private bytes','indexed_data_current_git_snapshot':'intentionally excluded pending rights review','missing_private_archive_entries':meta['missing'],'analysis_paths':code,'b2_pinned_source':b2,'external_public_deposit':'not performed','license_status':'not assigned by automation'}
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
assert all(x['tracked_files'] for x in code),code
