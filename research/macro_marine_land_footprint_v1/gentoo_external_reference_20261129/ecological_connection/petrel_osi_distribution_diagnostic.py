"""Bounded distribution diagnosis. No GPS or biological outcomes.
Official OSI-430-a user manual documents /reprocessed/ice/conc-cont-reproc/v3p0/monthly/YYYY.
Use anonymous provider FTP and actual current THREDDS top-level catalog.
No fast-track substitutions or unverified mirror. Report errors rather than
assuming any file name or catalog path is valid.
"""
import ftplib,io,json,re,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
import petrel_osi_continuation as c
ROOT="https://thredds.met.no/thredds/catalog/osisaf/osisaf.xml"
FTPDIR="/reprocessed/ice/conc-cont-reproc/v3p0/monthly"
MONTHS=(202112,202212,202312)
def refs(url):
    root=ET.fromstring(c.get(url))
    return [{"label":x.attrib.get(c.XL+"title","")+" "+x.attrib.get("name",""),"url":urllib.parse.urljoin(url,x.attrib.get(c.XL+"href",""))} for x in root.iter() if x.tag.endswith("}catalogRef")]
def ftp_files():
    out=[]
    try:
        with ftplib.FTP("osisaf.met.no",timeout=15) as f:
            f.login()
            for k in MONTHS:
                row=dict(month=k,transport="official FTP")
                try:
                    d=FTPDIR+"/"+str(k//100);f.cwd(d)
                    names=[n.rsplit("/",1)[-1] for n in f.nlst()]
                    pat=r"ice_conc_sh_ease2-250_icdr-v3p[01]_"+str(k)+r"\.nc"
                    sel=[n for n in names if re.fullmatch(pat,n)]
                    row.update(directory=d,n_entries=len(names),matches=sel)
                    assert len(sel)==1,"exact nominal monthly file unavailable"
                    buf=io.BytesIO()
                    def block(b):
                        buf.write(b)
                        assert buf.tell()<=4_000_000
                    f.retrbinary("RETR "+sel[0],block)
                    _,rec=c.parse(buf.getvalue(),k,"OSI-430-a","ftp://osisaf.met.no"+d+"/"+sel[0])
                    row.update(receipt=rec)
                except Exception as e:row["error"]=repr(e)
                out.append(row)
    except Exception as e:out.append(dict(error=repr(e),transport="official FTP"))
    return out
def main():
    out=Path("out_distribution");out.mkdir(exist_ok=True)
    catalogs=[]
    for u in (ROOT,"https://thredds.met.no/thredds/catalog/osisaf/osisaf_cdrseaiceconc.xml"):
        try:catalogs.append(dict(url=u,refs=refs(u)))
        except Exception as e:catalogs.append(dict(url=u,error=repr(e)))
    # Catalog entries actually listed by provider; report relevant entries only
    # for a second level, without blindly retrying obsolete URLs.
    extra=[]
    for row in catalogs:
        for r in row.get("refs",[]):
            l=(r["label"]+" "+r["url"]).lower()
            if ("conc" in l or "430" in l) and "drift" not in l and "amsr" not in l:
                try:extra.append(dict(url=r["url"],refs=refs(r["url"])))
                except Exception as e:extra.append(dict(url=r["url"],error=repr(e)))
    result=dict(catalogs=catalogs,subcatalogs=extra,ftp=ftp_files())
    (out/"osi_distribution.json").write_text(json.dumps(result,indent=2))
    print("OSI_DISTRIBUTION",json.dumps(result),flush=True)
if __name__=="__main__":main()
