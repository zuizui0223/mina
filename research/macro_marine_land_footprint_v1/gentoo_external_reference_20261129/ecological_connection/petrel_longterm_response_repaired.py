"""Acquisition-only repair. Original frozen biological analysis unchanged.
Before opening behavior outcomes, verify 2020 CDR and all three continuation
months via actual provider bytes and exact grid/quality schema. The prior
response code is called unchanged with a cached ICDR adapter for the 3 dates.
Do not proceed on failed source compatibility. Never change sample/thresholds.
"""
import json
from pathlib import Path
import petrel_osi_continuation as cont
import petrel_longterm_response as response
def main():
    out=Path("out_response");out.mkdir(exist_ok=True)
    old=response.old
    saved=old.acquire
    u=old.BASE.format(year=2020,k=202012)
    _,cdr=cont.parse(cont.get(u),202012,"OSI-450-a1",u)
    cached={};receipts=[]
    for k in (202112,202212,202312):
        a=cont.acquire(k);_,d,r=a
        if d is not None:
            try:cont.compatible(cdr,r);r["compatible"]=True
            except Exception as e:r["compatible"]=False;r["compatibility_error"]=repr(e)
        cached[k]=a;receipts.append(r)
    audit=dict(cdr=cdr,continuation=receipts,gate=all(r.get("compatible") for r in receipts))
    (out/"osi_continuation_audit.json").write_text(json.dumps(audit,indent=2))
    print("OSI_CONTINUATION_GATE",json.dumps(audit),flush=True)
    assert audit["gate"],"official continuation compatibility gate"
    def acquire(k):
        return cached[k] if k>202012 else saved(k)
    old.acquire=acquire
    response.main(out)
if __name__=="__main__":main()
