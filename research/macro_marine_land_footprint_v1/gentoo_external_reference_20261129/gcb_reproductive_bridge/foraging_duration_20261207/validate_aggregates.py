"""Replay held-season predictions independently from the published seasonal aggregates."""
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd

def main(root):
    seasons=pd.read_csv(root/"survey_seasons.csv")
    saved=pd.read_csv(root/"held_seasons.csv")
    physical=pd.read_csv(root/"physical_seasons.csv")
    recent=json.loads((root/"scores.json").read_text())
    assert not seasons.duplicated(["program","year"]).any()
    assert not physical.duplicated(["site","year","multiplier"]).any()
    assert len(seasons)==13 and len(saved)==10 and len(physical)==216
    climate=physical[physical.multiplier==1].set_index(["site","year"])
    for name in ("local_sic","compound_unmatched","local_temperature","local_salinity"):
        tested=climate.loc[list(zip(seasons.site,seasons.year)),name]
        np.testing.assert_allclose(tested,seasons[name],rtol=0,atol=1e-12)
    for result in recent["sites"]:
        g=seasons[seasons.program==result["program"]].set_index("year")
        f=saved[saved.program==result["program"]].set_index("year")
        assert set(g.index)==set(f.index) and len(g)==result["seasons"]
        assert g.trips.sum()=={"Michelot":389,"Watanabe":507}[result["program"]]
        for model,terms in {"mean":[],"ice":["local_sic"],"ice_compound":["local_sic","compound_unmatched"]}.items():
            errors=[]
            for yr in g.index:
                train=g.drop(yr)
                X=train[terms].to_numpy();S=X.std(axis=0);S[S<1e-12]=1
                Z=(X-X.mean(axis=0))/S
                A=np.column_stack([np.ones(len(train)),Z])
                penalty=np.diag([0]+[1]*len(terms))
                est=np.linalg.lstsq(np.vstack((A,penalty)),np.r_[np.log(train.hours),np.zeros(len(terms)+1)],rcond=None)[0]
                pred=est[0]+((g.loc[yr,terms].to_numpy(dtype=float)-X.mean(axis=0))/S)@est[1:]
                np.testing.assert_allclose(np.exp(pred),f.loc[yr,model+"_predicted_hours"],rtol=1e-10)
                errors.append(abs(pred-np.log(g.loc[yr,"hours"])))
            np.testing.assert_allclose(np.mean(errors),result[model],rtol=0,atol=1e-10)
    print("Verified all 13 source-season joins and all 30 held-season predictions.")
if __name__=="__main__":main(Path(sys.argv[1]))
