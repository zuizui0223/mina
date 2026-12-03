"""Reconcile the actual radius input catalogue against archived verified citations.
Metadata only: no raw climate, breeding or GPS rows are included.
The collection licence is not a blanket licence for the integrated dataset.
"""
import sys,json,csv
from pathlib import Path
from collections import Counter

def readcsv(p):
    with p.open(newline="",encoding="utf-8-sig") as f:return list(csv.DictReader(f))
def writecsv(p,rows):
    cols=list(dict.fromkeys(k for r in rows for k in r))
    with p.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
def storekey(r):
    return tuple(str(r[k]) for k in ("source_id","institution_id","member_id","variable_id","experiment_id","grid_label","table_id","version"))+(r["zstore"].rstrip("/"),)
def collectionkey(r):
    return tuple(r[k] for k in ("source_id","institution_id","experiment_id"))
def main(catalog,roster,citations,out):
    out.mkdir(parents=True,exist_ok=True)
    models=set(json.loads((roster/"roster.json").read_text())["sets"]["expanded"])
    assert len(models)==27
    stores=[r for r in json.loads((catalog/"metadata_receipt.json").read_text())["stores"] if r["source_id"] in models]
    assert len(stores)==243 and all(r["status"]=="verified_metadata" for r in stores)
    assert len({storekey(r) for r in stores})==243
    assert set(Counter(r["source_id"] for r in stores).values())=={9}
    assert len({r["institution_id"] for r in stores})==16
    assert set((r["variable_id"],r["experiment_id"]) for r in stores)=={(v,e) for v in ("siconc","sos","tos") for e in ("historical","ssp245","ssp585")}
    old=readcsv(citations/"CMIP6_441_STORE_CROSSWALK.csv")
    primary=[r for r in old if r.get("role")=="primary"]
    assert len(primary)==243
    index={storekey(r):r for r in primary}
    assert len(index)==243
    assert set(index)=={storekey(r) for r in stores},"Exact primary store identity mismatch"
    coll=readcsv(citations/"CMIP6_COLLECTION_CITATIONS.csv")
    by={collectionkey(r):r for r in coll}
    assert len(coll)==len(by)==81
    assert len({r["collection_doi"] for r in coll})==81
    assert all(r["registry_status"]=="VERIFIED" and r["cv_license"]=="CC BY 4.0" for r in coll)
    rows=[]
    compared_hashes=0
    for r in sorted(stores,key=storekey):
        o=index[storekey(r)];c=by[collectionkey(r)]
        assert o["collection_doi"]==c["collection_doi"]
        if o.get("metadata_sha256"):
            assert o["metadata_sha256"]==r["metadata_sha256"]
            compared_hashes+=1
        rows.append({k:r[k] for k in ("source_id","institution_id","member_id","variable_id","experiment_id","grid_label","table_id","version","zstore","metadata_sha256")}|
            {k:c[k] for k in ("collection_doi","cv_citation","cv_license","registry_status","registry_rights","registry_metadata_sha256")})
    assert {collectionkey(r) for r in rows}==set(by)
    writecsv(out/"CMIP6_RADIUS_243_STORE_CROSSWALK.csv",rows)
    writecsv(out/"CMIP6_RADIUS_81_COLLECTION_CITATIONS.csv",coll)
    (out/"CMIP6_RADIUS_DATA_REFERENCES.md").write_text("# CMIP6 data references for the radius candidate\n\nOne citation per experiment-level collection. Exact input store identities in the companion 243-store crosswalk; collection DOIs do not identify individual Zarr stores.\n\n"+"\n".join("- "+c["cv_citation"] for c in sorted(coll,key=collectionkey))+"\n")
    receipt=dict(status="EXACT_RADIUS_CITATION_MATCH",models=27,institutions=16,stores=243,collections=81,metadata_hash_comparisons=compared_hashes,cv_license_counts=dict(Counter(r["cv_license"] for r in coll)),catalogue_artifact=15454259117,citation_artifact=15468415536,limits="Archived official CV and DataCite records; exact radius catalogue identities; not a fresh native-grid download or permission to distribute composite data.")
    (out/"citation_reconciliation.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("RADIUS_CITATION_QA",json.dumps(receipt),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:5]))
