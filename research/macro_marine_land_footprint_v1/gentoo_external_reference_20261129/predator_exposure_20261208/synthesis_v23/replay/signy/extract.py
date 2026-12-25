"""Verify archived BAS-derived pressure summaries and prepare the restricted Signy inputs."""
from pathlib import Path
import numpy as np, pandas as pd, zipfile, hashlib,sys
root=Path(__file__).resolve().parent
pins={'ADPE':'f25dd2c3ecdaadd17fdcfe50f66d4436cad3b4c9b42701597ced5af6121aad4d','GEPE':'1d4b26de9f86b41c604f6ace1d5362b856cf0af7413223bba2b561ca38ad3fc4','CHPE':'f13f573448e432b785b9b1bcd1acb7638b8996726437047b87a19ccc655f8b6e'}
sha=lambda b:hashlib.sha256(b).hexdigest()
records=[]
for sp,pin in pins.items():
    p=Path(sys.argv[1])/f'external-depth-{sp}.zip'
    assert sha(p.read_bytes())==pin
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for line in z.read("SHA256SUMS").decode().splitlines():
            digest,name=line.split(maxsplit=1)
            assert sha(z.read(name.lstrip('*').removeprefix('./')))==digest
        a=pd.read_csv(z.open("envelopes.csv"),float_precision='round_trip')
        assert a.species.eq(sp).all()
        a=a[(a.site=='SI') & (a.window_min==61) & (a['quantile']==0.95)]
        keys=['species','anon']
        def take(kind,bnd):
            return a[(a.kind==kind)&(a.boundary_m==bnd)][keys+['season','stage','cap']]
        b=take('time_samples',0).merge(take('dive_max',1),on=keys+['season','stage'],how='outer',validate='1:1',indicator=True,suffixes=('_time','_dive'))
        assert b._merge.eq('both').all()
        b=b.sort_values('anon').drop(columns=['_merge','anon'])
        b['index_within_species']=np.arange(1,len(b)+1)
        records.append(b)
tags=pd.concat(records,ignore_index=True)
assert tags.groupby('species').size().to_dict()=={'ADPE':47,'CHPE':118,'GEPE':11}
tags.to_csv(root/'inputs/Signy_q95.csv',index=False)
