"""Verify the published Adélie count file against the pinned preprint and rerun Stage 10b QC."""
import hashlib
import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

DOI = "10.5281/zenodo.10953627"
RECORD = "https://zenodo.org/api/records/10953627"
PREPRINT = "https://raw.githubusercontent.com/ViollatLise/MultispeciesIPM_skua_adelie/8f173a94e5c7bcc898d937ebe28d864452da3464/Data/count_adelie.csv"

def read(url):
    with urllib.request.urlopen(url,timeout=30) as response:
        return response.read()

def main():
    prior_qc = Path(__file__).with_name("audit_stage10b_viollat_preprint_counts.py")
    spec = importlib.util.spec_from_file_location("stage10b",prior_qc)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    record=json.loads(read(RECORD))
    assert record["doi"]==DOI and record["metadata"]["license"]["id"]=="cc-by-4.0"
    count_file, = [f for f in record["files"] if f["key"]=="count_adelie.csv"]
    raw=read(count_file["links"]["self"])
    assert len(raw)==count_file["size"] and "md5:"+hashlib.md5(raw).hexdigest()==count_file["checksum"]
    assert raw==read(PREPRINT)
    qc=module.audit(raw)
    assert qc["numeric_qc_pass"]==14 and len(qc["adjacent_contrasts"])==13
    result=dict(doi=DOI,record_url=RECORD,license=record["metadata"]["license"]["id"],
                file=count_file["key"],bytes=len(raw),provider_checksum=count_file["checksum"],
                sha256=hashlib.sha256(raw).hexdigest(),preprint_source=PREPRINT,
                byte_identical=True,fields=raw.splitlines()[0].decode().split(";"),qc=qc)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8",newline="\n")

if __name__=="__main__":
    main()
