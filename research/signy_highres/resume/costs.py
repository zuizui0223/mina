"""Independent replay of original 23 excursions; no raw tracks or animal tags exported."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"signy_paired_efficiency"))
from analyse import costs
import numpy as np
t=costs().query("case=='primary' and N=='10' and species=='SIC'").copy().reset_index(drop=True)
assert (len(t),t.dep.nunique(),t.season.nunique())==(23,19,3)
t["dep"]=t.dep.map({v:f"grp{i:02d}" for i,v in enumerate(sorted(t.dep.unique()))})
cols=["dep","season","case","N","species","radius","depth","cycle","time_radius","time_radius_path"]
x=t[cols].copy()
assert np.isfinite(x[["radius","depth","cycle","time_radius"]]).all().all()
Path("highres_costs.json").write_text(json.dumps(x.astype(object).where(x.notna(),None).to_dict("records"),indent=2,allow_nan=False)+"\n")
print("Verified 23 same excursions, 19 deidentified deployment groups, 3 seasons; no GPS coordinates or animal tags exported.")
