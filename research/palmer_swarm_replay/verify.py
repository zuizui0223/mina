from pathlib import Path
import sys,json,math
import numpy as np
import pandas as pd
from replay import classify
def verify(folder,reference):
 actual=json.loads((folder/'result.json').read_text())
 expected=json.loads(reference.read_text())
 if actual.keys()!=expected.keys():raise ValueError('Schema changed')
 for k,v in expected.items():
  if not math.isclose(actual[k],v,rel_tol=0,abs_tol=1e-7):raise ValueError(f'{k} changed: {actual[k]} vs {v}')
 daily=pd.read_csv(folder/'daily.csv')
 s=pd.read_csv(folder/'summary.csv')
 if len(s)!=9 or daily.duplicated(['offset','width','date']).any():raise ValueError('Incomplete or duplicate cells')
 for row in s.itertuples():
  g=daily[(daily.offset==row.offset)&(daily.width==row.width)]
  np.testing.assert_allclose([row.observed,row.expected,row.conditional,row.difference],g[['observed','expected','conditional','difference']].mean(),atol=1e-8)
  np.testing.assert_allclose(g.difference,g.observed-g.expected,atol=1e-9)
 top=np.array([True,False,False]);low=~top
 def check(a,b):np.testing.assert_array_equal(classify(np.array(a),np.array([0.,0.]),top,low),b)
 check([[2,1],[0,2],[2,0]],[0,0,0])
 check([[2,1],[0,0],[np.nan,0]],[0,1,0])
 check([[0,0],[0,0],[2,2]],[0,0,0])
 print('Verified source-derived counts, percentages, date summaries and joint-match logic.')
if __name__=='__main__':verify(Path(sys.argv[1]),Path(__file__).with_name('expected.json'))
