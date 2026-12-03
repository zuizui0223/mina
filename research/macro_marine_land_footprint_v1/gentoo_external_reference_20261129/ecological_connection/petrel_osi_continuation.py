"""Source-only repair for OSI-450-a1 end-of-2020 boundary. No response outcomes.
Resolve nominal monthly OSI-430-a via provider THREDDS catalog, reject fast-track,
AMSR variants, and daily files. Preserve CDR reader unchanged. Verify each date,
version, grid fingerprint, fill values, scale, flag meanings and units against
the last CDR month. No interpolation, no relaxed environmental support gates.
"""
import datetime as dt,hashlib,io,json,re,urllib.request,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import h5py
import gps_sic_truncation as old
CAT="https://thredds.met.no/thredds/catalog/osisaf/osisaf_crepseaiceconc.xml"
FS="https://thredds.met.no/thredds/fileServer/"
NS={"t":"http://www.unidata.ucar.edu/namespaces/thredds/InvCatalog/v1.0"}
XL="{http://www.w3.org/1999/xlink}"
def get(url,cap=4_000_000):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Antarctic-research-source-audit/1.0"}),timeout=40) as f:
        b=f.read(cap+1)
    assert len(b)<=cap
    return b
def locate(k):
    y=str(k//100)
    pattern=re.compile(r"^ice_conc_sh_ease2-250_icdr-v3p[01]_"+str(k)+r"\.nc$")
    queue=[(CAT,0)];seen=set();attempts=[]
    while queue and len(seen)<65:
        url,depth=queue.pop(0)
        if url in seen or depth>6:continue
        seen.add(url)
        try:
            root=ET.fromstring(get(url))
        except Exception as e:
            attempts.append([url,repr(e)]);continue
        for x in root.iter():
            if x.tag.endswith("}dataset"):
                path=x.attrib.get("urlPath","")
                if pattern.fullmatch(path.rsplit("/",1)[-1]):
                    return FS+path,dict(catalog=url,visited=len(seen))
        refs=[]
        for x in root.iter():
            if x.tag.endswith("}catalogRef"):
                href=x.attrib.get(XL+"href","")
                label=x.attrib.get(XL+"title","")+" "+x.attrib.get("name","")+" "+href
                l=label.lower()
                if not href or "amsr" in l or "fast" in l or re.search(r"\b(19\d\d|20\d\d)\b",l) and y not in l:continue
                u=urllib.parse.urljoin(url,href)
                if urllib.parse.urlparse(u).hostname!="thredds.met.no":continue
                score=10*("month" in l)+5*(y in l)-5*("daily" in l)-5*("index" in l)
                refs.append((score,u,depth+1))
        queue=[(u,d) for s,u,d in sorted(refs,reverse=True)]+queue
    raise ValueError("nominal monthly ICDR not resolved: "+json.dumps(dict(visited=sorted(seen),errors=attempts))[:12000])
def norm(x):
    if isinstance(x,np.ndarray):return [norm(a) for a in x.tolist()] if x.ndim else norm(x.item())
    if isinstance(x,np.generic):return norm(x.item())
    if isinstance(x,bytes):return x.decode(errors="replace")
    return x
def schema(f):
    out={}
    for v in ("ice_conc","status_flag","time","lat","lon"):
        q=f[v]
        out[v]=dict(shape=list(q.shape),attrs={k:norm(q.attrs[k]) for k in ("units","scale_factor","add_offset","_FillValue","flag_masks","flag_values","flag_meanings","calendar") if k in q.attrs})
    return out
def parse(b,k,product,url):
    with h5py.File(io.BytesIO(b),"r") as f:
        ver=norm(f.attrs["product_version"])
        assert ver==("3.1" if product=="OSI-450-a1" else "3.0") or (product=="OSI-430-a" and ver=="3.1"),ver
        t=dt.datetime(1978,1,1)+dt.timedelta(seconds=float(f["time"][0]))
        assert 100*t.year+t.month==k,(k,t)
        la=f["lat"][:].ravel();lo=f["lon"][:].ravel()
        fp=hashlib.sha256(np.ascontiguousarray(np.column_stack([la,lo])).tobytes()).hexdigest()
        raw=f["ice_conc"][0].ravel();flag=f["status_flag"][0].ravel()
        sic=raw*float(np.asarray(f["ice_conc"].attrs["scale_factor"]).ravel()[0])
        good=(raw!=int(np.asarray(f["ice_conc"].attrs["_FillValue"]).ravel()[0]))&(flag!=int(np.asarray(f["status_flag"].attrs["_FillValue"]).ravel()[0]))&((flag&3)==0)&(sic>=0)&(sic<=100)
        rec=dict(month=k,status="VERIFIED",product=product,version=ver,url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),grid_sha256=fp,schema=schema(f))
        return (la,lo,sic,good,fp),rec
def acquire(k):
    if k<=202012:return old.acquire(k)
    try:
        u,discovery=locate(k);b=get(u)
        data,rec=parse(b,k,"OSI-430-a",u);rec["discovery"]=discovery
        return k,data,rec
    except Exception as e:return k,None,dict(month=k,status="FAILED",product="OSI-430-a",error=repr(e))
def compatible(cdr,icdr):
    assert cdr["grid_sha256"]==icdr["grid_sha256"],"grid differs"
    for v in ("ice_conc","status_flag","time","lat","lon"):
        a,b=cdr["schema"][v],icdr["schema"][v]
        assert a["shape"]==b["shape"],(v,"shape")
        assert a["attrs"]==b["attrs"],(v,a["attrs"],b["attrs"])
def main():
    out=Path("out_osi");out.mkdir(exist_ok=True)
    u=old.BASE.format(year=2020,k=202012)
    d0,cdr=parse(get(u),202012,"OSI-450-a1",u)
    rows=[]
    for k in (202112,202212,202312):
        _,d,r=acquire(k)
        if d is not None:
            try:compatible(cdr,r);r["compatible"]=True
            except Exception as e:r["compatible"]=False;r["compatibility_error"]=repr(e)
        rows.append(r)
    result=dict(cdr=cdr,continuation=rows,gate=all(r.get("compatible") for r in rows))
    (out/"osi_continuation.json").write_text(json.dumps(result,indent=2))
    print("OSI_CONTINUATION",json.dumps(result),flush=True)
    assert result["gate"],"continuation gate"
if __name__=="__main__":main()
