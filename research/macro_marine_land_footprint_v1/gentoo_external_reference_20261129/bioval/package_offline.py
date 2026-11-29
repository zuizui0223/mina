"""Create the deterministic, offline validation archive from the staged sources."""
import argparse
import hashlib
from pathlib import Path
import zipfile

FILES = [
    'bioval/OFFLINE.md','bioval/PROTOCOL.md','bioval/run_all.py','bioval/package_offline.py',
    'bioval/counts/assemble.py','bioval/counts/README.md','bioval/climate/build_external.py',
    'bioval/climate/score_tiles.py','bioval/climate/README.md',
    'bioval/polynya/build.py','bioval/polynya/README.md',
    'bioval/analysis/validate.py','bioval/analysis/strict.py','bioval/analysis/paired_contrast.py',
    'bioval/audit/blind_primary.py',
    'bioval/counts/raw/release.json','bioval/counts/raw/sites.csv',
    'bioval/counts/raw/p1.csv','bioval/counts/raw/p2.csv',
    'inputs/frame.zip','inputs/future.zip','bioval/climate/hydro.zip','bioval/polynya/v29.zip',
    'global/reference_audit.csv','global/ssi2011_audit.csv','global/roster.csv',
    'global/final_env/reference_climate.csv','global/final_env/source_receipt.json',
    'global/final_env/status.json','global/ssi2011env/source_receipt.json',
    'global/ssi2011env/status.json','inputs/atlantic_sites.csv',
    'global/build_roster.py','global/ssi2011_named.csv',
    'sources/herman_positive_sites.csv','sources/herman_excluded_rows.csv',
    'sources/ssi_2011_breeding_sites.csv','sources/atlantic_camera_evidence.csv',
    'sources/crozet_breeding_sites.csv','sources/macquarie_breeding_sites.csv','sources/marion_breeding_sites.csv',
    'sources/south_georgia_gentoo_confirmed.csv','bioval/polynya/upstream/verified.json',
]


def pack(root, dest):
    files={n:(root/n).read_bytes() for n in sorted(FILES)}
    manifest=''.join(hashlib.sha256(data).hexdigest()+'  '+n+'\n' for n,data in files.items())
    files['manifest.sha256']=manifest.encode()
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for n,data in sorted(files.items()):
            info=zipfile.ZipInfo(n,date_time=(2026,1,1,0,0,0))
            info.create_system=3;info.external_attr=0o100644 << 16
            archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--output',type=Path,default=Path(__file__).with_name('offline_inputs.zip'))
    args=p.parse_args();pack(args.root,args.output)
