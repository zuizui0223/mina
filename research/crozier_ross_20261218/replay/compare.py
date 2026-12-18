import pandas as pd
from pathlib import Path
for name,keys in [('scores','area tile model scenario group'),('coverage','area tile model'),('models','area group model'),('summary','area group'),('paired_delta','tile block model'),('blocks','block'),('omissions','omitted_model')]:
 def read(folder):
  return pd.read_csv(Path(folder)/(name+'.csv')).set_index(keys.split(),verify_integrity=True).sort_index()
 a,b=read('.'),read('..')
 pd.testing.assert_frame_equal(a,b,atol=1e-8,rtol=0)
 print(name,len(a),'rows verified')
