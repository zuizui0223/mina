"""Stage private derived summaries from an unpacked v0.23 author review folder and older GPS audit."""
from pathlib import Path
import json,hashlib,sys,subprocess
R=Path(__file__).resolve().parent
I=R/'input'
expected=json.loads((I/'constants.json').read_text())['inputs']
root=Path(sys.argv[1]).resolve()
src=['tables/S1_coastal_tiles.csv','tables/TableS6_CMIP6_model_roster.csv','replay/paired_depth/tables/TableS14.csv','replay/fig4/figure4_tile.csv','replay/signy/inputs/Signy_q95.csv']
assert set(expected)=={Path(k).name for k in src}
for f in src:
    p=root/f
    data=p.read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected[p.name]:raise ValueError(f)
    (I/p.name).write_bytes(data)
subprocess.run([sys.executable,str(R/'gps_summary.py'),str(Path(sys.argv[2]).resolve())],cwd=I,check=True)
if hashlib.sha256((I/'Signy_GPS_species_footprints.csv').read_bytes()).hexdigest()!= '458e8956bf8e23a983226e73c565caf1a6d4932e4f90e98c86b4b83284b4d20b':raise ValueError('GPS summary mismatch')
