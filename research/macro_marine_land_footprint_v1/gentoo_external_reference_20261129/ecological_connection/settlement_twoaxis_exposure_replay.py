"""Acquisition-only retry of fixed two-axis exposure (run 47250397711).
199907 CDR request timed out. No change in biological or physical estimand.
Require exact ice-file and EN4-array hashes from completed support run
47249612461 before accepting computed exposure. Retry the same official
CDR file at most twice with the existing source parser. No substitute
product, no new coverage thresholds, no outcome access.
"""
import json,sys
from pathlib import Path
import settlement_twoaxis_exposure as x
def main(frame,prior,out):
    out.mkdir(exist_ok=True,parents=True)
    saved=x.ice.acquire
    def acquire(k):
        kk,d,r=saved(k)
        if d is not None:return kk,d,r
        url=x.ice.BASE.format(year=k//100,k=k)
        for i in range(2):
            try:
                b,_=x.fetch(url,4_000_000)
                d,r=x.cont.parse(b,k,"OSI-450-a1",url)
                r["retry_after_timeout"]=True
                return k,d,r
            except Exception as e:r={"month":k,"status":"FAILED","url":url,"error":repr(e)}
        return k,None,r
    x.ice.acquire=acquire
    old_ice=x.ice_fields
    reference={r["month"]:r["sha256"] for r in json.loads((prior/"ice_receipts.json").read_text())}
    assert len(reference)==62
    def ice_fields(keys,out):
        d=old_ice(keys,out)
        now={r["month"]:r["sha256"] for r in json.loads((out/"ice_receipts.json").read_text())}
        assert now==reference,"Ice bytes differ from verified antecedent support"
        print("SETTLEMENT_ICE_BYTE_REPLAY_PASS",len(now),flush=True)
        return d
    x.ice_fields=ice_fields
    old_en=x.en4.load_en4
    ref_en=json.loads((prior/"en4_receipt.json").read_text())
    def en(keys):
        la,lo,d,receipt=old_en(keys)
        for k in ("snapshot","depth_m","units","dims","grid_sha256","months"):
            assert receipt[k]==ref_en[k],("EN4 support replay",k)
        print("SETTLEMENT_EN4_ARRAY_REPLAY_PASS",len(receipt["months"]),flush=True)
        return la,lo,d,receipt
    x.en4.load_en4=en
    x.main(frame,out)
    a=json.loads((prior/"support.json").read_text());b=json.loads((out/"support.json").read_text())
    assert a["tiles"]==b["tiles"] and a["masks"]==b["masks"]
    print("SETTLEMENT_TWOAXIS_EXACT_SUPPORT_REPLAY",json.dumps({"status":"PASS","n_tile_year":b["n_tile_year"],"n_tiles":len(b["tiles"]),"ice_months":62,"en4_months":62}),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
