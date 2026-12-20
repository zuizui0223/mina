"""Public GLORYS12V1 route for the frozen Signy daily analysis.

2026-12-20 pre-score audit. BAS v2 header and deployment metadata did
not establish UTC (Actions 50556593846). Run 50556491383 stopped before
inference. https://gdex.ucar.edu/datasets/d010049/ identifies GLORYS12V1
but does not establish the 202311 release for the analysed daily fields.
Record independent release documentation or a reference comparison for
all daily subsets under gdex_release in utc_evidence.json. Bind the review
to the printed manifest digest. A matching digest alone is insufficient.
"""
from pathlib import Path
import json,hashlib
import numpy as np
import pandas as pd
import audit
from run_b import read_rows,connect
from model import changes,estimate

DAY=86400000000000

def block_reason(proof,manifest):
    """Validate documentation structure. Scientific review remains manual."""
    evidence=json.loads(proof.read_text()) if proof.is_file() else {}
    missing=[]
    def documented(item):
        return (item.get('reference','').startswith('https://') and
                item.get('verification','').strip())
    for source in ('gps','tdr','glorys'):
        item=evidence.get(source,{})
        if not (documented(item) and item.get('time_basis')=='UTC' and
                sorted(item.get('seasons',[]))==[2011,2013,2015,2018]):
            missing.append(source+' UTC evidence')
    release=evidence.get('gdex_release',{})
    digest=hashlib.sha256(manifest.read_bytes()).hexdigest()
    print('GDEX manifest SHA256',digest)
    if not (documented(release) and release.get('source')=='d010049' and
            release.get('dataset')=='cmems_mod_glo_phy_my_0.083deg_P1D-m' and
            release.get('version')=='202311' and release.get('equivalent') is True and
            release.get('manifest_sha256')==digest):
        missing.append('GDEX equivalence to CMEMS 202311 for this manifest')
    return ', '.join(missing)

def support_ceiling(rows,wet):
    """Necessary condition for full rank, conditional on supplied dates.
    Use only the ID, season and later block. Never fit or read a response.
    """
    keys=sorted({(rows[h][0],s,t//7) for h,s,pairs in wet for t,c in pairs})
    if not keys:
        return
    dep,season,block=map(np.asarray,zip(*keys))
    dep=pd.factorize(dep,sort=True)[0]
    block=pd.factorize(block,sort=True)[0]
    season,labels=pd.factorize(season,sort=True)
    rng=np.random.Generator(np.random.PCG64(20261218))
    def present(idx):
        n=idx.max()+1
        return np.bincount(rng.integers(n,size=n),minlength=n)[idx]>0
    missed=np.zeros(len(labels),dtype=int)
    complete=0
    for _ in range(9999):
        keep=present(dep)&present(block)
        absent=np.bincount(season[keep],minlength=len(labels))==0
        missed+=absent
        complete+=int(not absent.any())
    print('Conditional upper bound on full-rank replicates',complete,'of 9999',
          'required 9500. Missing season counts',dict(zip(map(str,labels),missed.tolist())))

def main():
    rows=read_rows()
    ys,xs,ocean,wet=audit.main([(s,t//DAY,xy,None) for _,s,t,xy,_,_ in rows])
    support_ceiling(rows,wet)
    status=Path('status.txt')
    proof=Path('../research/signy_daily/utc_evidence.json')
    manifest=Path('gdex_manifest.csv')
    reason=block_reason(proof,manifest)
    if reason:
        msg='BLOCKED before inference: '+reason+'. Only provisional coverage available.'
        status.write_text(msg+'\n')
        print('::warning::'+msg)
        return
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
