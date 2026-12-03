"""Public metadata/file-manifest only. No observation outcomes opened, no data reuse permission inferred.
Resolve DataCite record, then use documented Dataverse public metadata API on the
registered landing host if it is an InDoRES host. Do not bypass login, CAPTCHA,
restrictions or download terms. Record size, format, description, checksums and
restriction flags; do not download data. AADC records are candidates pending
originator contact and applicable team policy. No external correspondence.
"""
import json,hashlib,urllib.request,urllib.parse
from pathlib import Path
DOIS=["10.48579/PRO/SKYU5N","10.48579/PRO/ZX72PZ"]
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Antarctic-research-source-audit/1.0","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=35) as f:
        b=f.read(12000001)
        assert len(b)<=12000000,"metadata response too large"
        return json.loads(b),dict(final_url=f.geturl(),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
def audit(doi):
    row={"doi":doi}
    try:
        doc,receipt=get("https://api.datacite.org/dois/"+urllib.parse.quote(doi,safe="/"))
        a=doc["data"]["attributes"]
        row.update(datacite_receipt=receipt,title=a.get("titles"),publisher=a.get("publisher"),
                   landing=a.get("url"),rights=a.get("rightsList"),dates=a.get("dates"),
                   descriptions=a.get("descriptions"))
        u=urllib.parse.urlparse(a["url"])
        if u.scheme!="https" or not (u.hostname=="data.indores.fr" or u.hostname.endswith(".indores.fr")):
            row["status"]="LANDING_HOST_REVIEW";return row
        api=urllib.parse.urlunparse((u.scheme,u.netloc,"/api/datasets/:persistentId/","",
            urllib.parse.urlencode({"persistentId":"doi:"+doi}),""))
        d,rec=get(api)
        v=d["data"]["latestVersion"]
        assert v.get("versionState")=="RELEASED",v.get("versionState")
        files=[]
        for f in v["files"]:
            b=f["dataFile"]
            files.append(dict(id=b.get("id"),name=f.get("label") or b.get("filename"),
                              directory=f.get("directoryLabel"),description=f.get("description") or b.get("description"),
                              bytes=b.get("filesize"),format=b.get("contentType"),restricted=f.get("restricted"),
                              checksum=b.get("checksum")))
        row.update(status="PUBLIC_MANIFEST_VERIFIED",dataverse_receipt=rec,files=files,
                   n_files=len(files),total_bytes=sum(x["bytes"] or 0 for x in files),
                   n_unrestricted=sum(x["restricted"] is False for x in files),
                   license=v.get("license"),termsOfUse=v.get("termsOfUse"),termsOfAccess=v.get("termsOfAccess"),
                   citation=v.get("citation"))
    except Exception as e:row.update(status="METADATA_HOLD",error=repr(e))
    return row
def main():
    out=Path("out_source");out.mkdir(exist_ok=True)
    rows=[audit(d) for d in DOIS]
    result=dict(sources=rows,limits="Metadata only; files not acquired; no stage, year, independence, actual outcome or reuse clearance inferred from filename alone.")
    (out/"source_audit.json").write_text(json.dumps(result,indent=2,ensure_ascii=False))
    for r in rows:
        print("LONGTERM_SOURCE",json.dumps({k:v for k,v in r.items() if k!="files"},ensure_ascii=False),flush=True)
        print("LONGTERM_FILE_SAMPLE",json.dumps(r.get("files",[])[:20],ensure_ascii=False),flush=True)
if __name__=="__main__":main()
