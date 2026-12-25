import pandas as pd
import numpy as np
from pathlib import Path
from shutil import copyfile

def check(actual, expected):
    np.testing.assert_allclose(actual,expected,atol=1e-7,rtol=0)

effort = pd.read_csv('effort/summary.csv').query("subset=='all'").sort_values(['species','status'])
check(effort.n,[11,11,38,38])
check(effort.s381_10,[36.82471461,3.75881918,32.41075891,3.81703715])
main = pd.read_csv('trips/summary.csv').query("subset=='main'").sort_values('status')
assert main.species.tolist()==['SIC','SIC'] and main.status.tolist()==['onlyH','shared']
check(main[['deployments','trips','pairs','hours','peaks']],[[18,33,1170,20.3069444444,355]]*2)
check(main.trip,[27.8259016967,2.5657053223])
check(main.draw,[26.3294486106,3.4382337077])
restricted = pd.read_csv('trips/restricted_summary.csv').sort_values('status')
restricted['percent'] = 100*restricted.restricted/restricted.mass
check(restricted.percent,[25.71651751209414, 2.9627147931381255])
support = pd.read_csv('trips/radii.csv.gz',usecols=['dep','trip','supported']).query('supported')
assert (support.dep.nunique(),support.trip.nunique())==(14,21)
out = Path('results')
out.mkdir(exist_ok=True)
for name, table in [('effort',effort),('main',main),('restricted',restricted)]:
    table.to_csv(out/(name+'.csv'),index=False)
    print(table.to_string(index=False))
copyfile(Path(__file__).with_name('inputs.csv'),out/'inputs.csv')
