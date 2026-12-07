"""Test the fixed coarse pairs with the same bird, or the same field subcolony, on both dates."""
from pathlib import Path
import pandas as pd
from match_days import records

ROOT=Path(__file__).resolve().parent

def main():
    fixed=pd.read_csv(ROOT/'coarse_pairs.csv').query("method=='primary'")
    rows=[]
    for site,g,metrics in records():
        if site not in ('Crozier','Petrels'): continue
        identity='bird' if site=='Crozier' else 'subcolony'
        for metric in metrics:
            for r in fixed.query('site==@site and metric==@metric').itertuples():
                pair=g[g.date.isin([r.near_date,r.far_date])].dropna(subset=[identity,metric])
                pivot=pair.groupby([identity,'date'])[metric].mean().unstack('date')
                if r.near_date not in pivot or r.far_date not in pivot:continue
                common=pivot[[r.near_date,r.far_date]].dropna()
                if common.empty:continue
                rows.append(dict(site=site,season=r.season,near_date=r.near_date,far_date=r.far_date,
                            metric=metric,comparison=identity,common=len(common),
                            difference=(common[r.far_date]-common[r.near_date]).mean()))
    pd.DataFrame(rows).to_csv(ROOT/'paired_sensitivity.csv',index=False,float_format='%.6f')

if __name__=='__main__':
    main()
