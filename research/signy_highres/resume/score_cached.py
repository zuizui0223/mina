"""Run unchanged native score with verified replayed per-trip inputs."""
import sys,json
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import score
def cached():
    t=pd.DataFrame(json.loads(Path("highres_costs.json").read_text()))
    assert (len(t),t.dep.nunique(),t.season.nunique())==(23,19,3)
    assert t["case"].eq("primary").all() and t["N"].eq("10").all() and t["species"].eq("SIC").all()
    med=t.groupby("dep")[["cycle","time_radius"]].median().median()
    np.testing.assert_allclose(med,[172.40961490570527,9217.89482092285],rtol=1e-12)
    print("Cached exact 23-trip replay verified; no raw BAS inputs used",flush=True)
    return t
score.costs=cached
score.main()
