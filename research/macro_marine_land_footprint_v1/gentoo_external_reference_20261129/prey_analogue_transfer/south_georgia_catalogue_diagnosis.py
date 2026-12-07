import hashlib,json,re,sys,zipfile
from pathlib import Path
from html.parser import HTMLParser
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
assert hashlib.sha256(p.read_bytes()).hexdigest()=="a9b6a91e7889140c9fe8472119152223c1713bc9b49542503dd4b6457be9d14e"
class P(HTMLParser):
    def __init__(self):super().__init__();self.anchors=[];self.title=False;self.text=[]
    def handle_starttag(self,t,a):
        d=dict(a)
        if t=="a":self.anchors.append({"href":d.get("href",""),"title":d.get("title",""),"onclick":d.get("onclick","")})
        if t=="title":self.title=True
    def handle_endtag(self,t):
        if t=="title":self.title=False
    def handle_data(self,x):
        if self.title:self.text.append(x)
results={}
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    receipts=json.loads(z.read("receipt.json"))
    for n in z.namelist():
        if not n.endswith("catalogue.html"):continue
        raw=z.read(n).decode("utf-8",errors="replace")
        h=P();h.feed(raw)
        label=n.split("/")[0]
        # Return only public catalogue metadata and link-generation context.
        candidates=[]
        for m in re.finditer(r"(?i)entry/get|entry/show|entryid|download|\.csv|\.zip|\.xlsx|json|child|file.?list|ramadda|access denied|sign in|captcha",raw):
            a=max(0,m.start()-100);b=min(len(raw),m.end()+160)
            fragment=raw[a:b].replace("\n"," ")
            if len(candidates)<100 and fragment not in candidates:candidates.append(fragment)
        rec={"title":h.text,"bytes":len(raw.encode()),"anchors":h.anchors[:100],"file_link_contexts":candidates}
        results[label]=rec
        print("SG_HTML "+json.dumps({"source":label,**rec},ensure_ascii=False,separators=(",",":")),flush=True)
(out/"html_diagnosis.json").write_text(json.dumps({"catalogue_receipts":receipts,"results":results,"source_retried":False,"effects_computed":False},indent=2)+"\n")
