"""Public GLORYS12V1 route for the frozen Signy daily analysis."""
from pathlib import Path
import json,hashlib
import numpy as np
import pandas as pd
import audit
from run_b import read_rows,connect
from model import changes,estimate

DAY=86400000000000

def main():
    rows=read_rows()
    ys,xs,ocean,wet=audit.main([(s,t//DAY,xy,None) for _,s,t,xy,_,_ in rows])
    status=Path('status.txt')
    proof=Path('../research/signy_daily/utc_evidence.json')
    if not proof.is_file():
        msg='BLOCKED before inference: missing source UTC documentation. Only provisional coverage available.'
        status.write_text(msg+'\n')
        print('::warning::'+msg)
        return
    evidence=json.loads(proof.read_text())
    for source in ('gps','tdr','glorys'):
        item=evidence[source]
        assert item['time_basis']=='UTC' and item['reference'].startswith('https://')
        assert item['verification'].strip() and sorted(item['seasons'])==[2011,2013,2015,2018]
    # Keep all supplied peaks. Dates outside candidate pairs stay missing.
    first=min(int(t.min())//DAY for _,_,t,*_ in rows if len(t))
    last=max(int(t.max())//DAY for _,_,t,*_ in rows if len(t))
    cube=np.full((last-first+1,len(ys),len(xs)),np.nan)
    for day,v in ocean.items():
        cube[day-first]=v.reshape(len(ys),len(xs))
    frame=pd.concat([connect(r,(ys,xs,first,cube)) for r in rows],ignore_index=True)
    p=changes(frame)
    expected={(rows[h][0],s,c,t) for h,s,pairs in wet for t,c in pairs}
    assert len(p)==len(expected) and set(zip(p.dep,p.season,p.cell,p.day))==expected
    out=estimate(p)
    for path in (proof,Path('gdex_manifest.csv')):
        out[path.name+'_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    report=json.dumps(out,indent=2,allow_nan=False,default=int)
    print(report)
    Path('result.json').write_text(report+'\n')
    status.write_text('B primary test (GDEX d010049)\n\n```json\n'+report+'\n```\n')

if __name__=='__main__':
    main()
