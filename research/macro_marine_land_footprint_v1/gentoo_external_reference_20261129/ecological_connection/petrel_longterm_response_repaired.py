"""Acquisition-only repair. Original frozen biological analysis unchanged.
Official FTP distribution was verified in run 47142906549/job 144382976502.
Pin all three continuation bytes, verify exact grid and quality schema against
2020 CDR. No claim that compatible schema eliminates calibration differences.
"""
import json,ftplib,io
from pathlib import Path
import petrel_osi_continuation as cont
import petrel_longterm_response as response
EXPECTED={202112:"3c25d0312d7b3c87385e9392b881d1992393be414d3a9fda58cdbb0a6fc1c9b5",
          202212:"e355714f44ae69cd687da32aa3ac2dd2ec2587067211503543f76bebc8f3f0ac",
          202312:"5a5a2c7bc92e3d58803d5cd62b90a1f506a94794ea57d0b98e42edf2581b7e7e"}
def main():
    out=Path("out_response");out.mkdir(exist_ok=True)
    old=response.old
    saved=old.acquire
    u=old.BASE.format(year=2020,k=202012)
    _,cdr=cont.parse(cont.get(u),202012,"OSI-450-a1",u)
    assert cdr["sha256"]=="7844570ad9b516c193e978bc6bfa6a20095f94ca7f30dd31113433f60871138e"
    cached={};receipts=[]
    with ftplib.FTP("osisaf.met.no",timeout=45) as ftp:
        ftp.login()
        for k,expected in EXPECTED.items():
            d="/reprocessed/ice/conc-cont-reproc/v3p0/monthly/"+str(k//100)
            n="ice_conc_sh_ease2-250_icdr-v3p0_"+str(k)+".nc"
            ftp.cwd(d)
            assert n in [x.rsplit("/",1)[-1] for x in ftp.nlst()]
            buf=io.BytesIO()
            def block(b):
                buf.write(b)
                assert buf.tell()<=4_000_000
            ftp.retrbinary("RETR "+n,block)
            data,r=cont.parse(buf.getvalue(),k,"OSI-430-a","ftp://osisaf.met.no"+d+"/"+n)
            assert r["sha256"]==expected,(k,"continuation checksum changed")
            cont.compatible(cdr,r);r["compatible"]=True
            cached[k]=(k,data,r);receipts.append(r)
    audit=dict(cdr=cdr,continuation=receipts,gate=True,source_run=47142906549,
               limit="Identical grids and encoding; no claim of perfect CDR/ICDR calibration equivalence.")
    (out/"osi_continuation_audit.json").write_text(json.dumps(audit,indent=2))
    print("OSI_CONTINUATION_GATE",json.dumps(audit),flush=True)
    def acquire(k):
        return cached[k] if k>202012 else saved(k)
    old.acquire=acquire
    response.main(out)
if __name__=="__main__":main()
