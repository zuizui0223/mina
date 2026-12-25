"""Build GCB v0.4 author-review package from verified v0.3, references and receipts.
No author identities, public deposit, or submitted status assumed."""
import json,re,shutil,sys
from pathlib import Path
from xml.etree import ElementTree as ET
import pandas as pd
from PIL import Image

def replace(t,a,b):
    assert t.count(a)==1,a
    return t.replace(a,b)
def run(v03,v02,citations,rights,replay,figs,notes,out):
    out.mkdir(parents=True,exist_ok=True)
    c=json.loads((citations/"citation_receipt.json").read_text())
    assert c["status"]=="CITATION_COMPLETE" and c["stores"]==441 and c["unique_dois"]==81
    cross=pd.read_csv(citations/"CMIP6_441_STORE_CROSSWALK.csv")
    assert len(cross)==441 and cross.collection_doi.nunique()==81 and cross.registry_status.eq("VERIFIED").all()
    refs=pd.read_csv(citations/"CMIP6_COLLECTION_CITATIONS.csv");assert len(refs)==81
    m=(v03/"GCB_MAIN_TEXT_v03.md").read_text();s=(v03/"GCB_SUPPORTING_INFORMATION_v03.md").read_text()
    a=m.index("CMIP6 ESGF collection citations");b=m.index("## Data availability statement",a)
    m=m[:a]+"### CMIP6 experiment-level data references\nThe 81 collections are cited below using the WCRP-CMIP official controlled-vocabulary citation table. Exact member, variable, grid, source version and metadata checksum for all 441 stores are in CMIP6_441_STORE_CROSSWALK.csv. Collection DOIs do not identify individual stores.\n"+"\n".join("- "+str(x).replace("doi:https://","https://") for x in refs.cv_citation)+"\n\n"+m[b:]
    m=replace(m,"We expanded the CMIP6 ensemble (Eyring et al., 2016) using the quality-controlled consolidated native-grid catalog.","We expanded the CMIP6 ensemble (Eyring et al., 2016; 81 experiment-level ESGF datasets cited in the References and CMIP6_441_STORE_CROSSWALK.csv) using the quality-controlled consolidated native-grid catalog.")
    m=replace(m,"Exact versioned CMIP6 stores and metadata identifiers are listed in the source inventory; formal collection-level citation completion for new sources remains an author-review gate.","All 81 experiment-level ESGF collection citations and their crosswalk to 441 exact versioned native stores, metadata identifiers and checksums are verified against the official WCRP-CMIP citation table and DataCite registrations.")
    m=replace(m,"[Before submission: finalize a persistent data/code link or documented approved access route consistent with GCB policy and the source-specific redistribution conditions. Do not claim a DOI, public release, or full original-grid replay before the relevant gates are met. Do not submit with this placeholder.]","[AUTHOR HOLD — before submission, confirm a lawful reviewer-access route and disclose any source-specific sharing restrictions to the editor. The retired NOAA/NSIDC G02202 v4-derived mixed optical table and Palmer mirror-containing tables are retained under controlled author access pending confirmation of distribution conditions. Public archival and code licensing remain to be approved; no new repository DOI or unrestricted availability is claimed. Do not submit with this unresolved author hold.]")
    s=s.replace("(formal experiment-level citation crosswalk incomplete)","(all 81 experiment-level collection DOIs verified; exact 441-store crosswalk supplied)")
    s=s.replace("Formal exact-source collection citations, access, redistribution and complete archive replay remain open.","Formal collection citations and exact-store crosswalk are complete; lawful access, redistribution and complete anonymous archive replay remain open.")
    s=s.replace("Dashed lines denote the corresponding historical common-frame shares.","Dashed lines in panel (a) denote corresponding historical common-frame shares.")
    # Preserve numerical evidence and source-specific restrictions.
    rr=json.loads((replay/"receipt.json").read_text());assert rr["status"]=="PASS_CURRENT_DERIVED_REPLAY"
    m=m.replace("The existing anonymous/derived archive has not been rebuilt or fully replayed.","A fresh derived-stage replay of the expanded 27-model, nested-member and all-subset analyses matched the archived numerical tables at the frozen tolerances. The earlier anonymous-format historical archive has not itself been rebuilt or fully replayed.")
    s += "\n\n### Final technical checks\nAll 81 ESGF collection DOIs and 441 exact stores were crosswalked and verified. The expanded primary, nested and all-subset calculations were freshly replayed from the verified native annual samples, with "+str(len(rr["comparisons"]))+" numerical tables matching the archived values at rtol 1e-9 and atol 1e-10. This is not raw-grid replay, independent biological confirmation, or strict replay of the earlier anonymous-format historical archive. Figures 3–5 retain the same numerical inputs and add geographic graticules; projected area and tile coordinates are unchanged. Source-specific sharing restrictions and author approval remain unresolved.\n"
    (out/"GCB_MAIN_TEXT_v04.md").write_text(m);(out/"GCB_SUPPORTING_INFORMATION_v04.md").write_text(s)
    shutil.copy2(v03/"GCB_COVER_LETTER_v03.md",out/"GCB_COVER_LETTER_v04.md")
    for p in [*v03.glob("Fig*.png"),*v03.glob("Fig*.svg")]:
        shutil.copy2(figs/p.name if (figs/p.name).exists() else p,out/p.name)
    for p in citations.iterdir():
        if p.is_file() and p.name!="SHA256SUMS":shutil.copy2(p,out/p.name)
    shutil.copy2(rights/"metadata_receipt.json",out/"rights_metadata_receipt.json")
    shutil.copy2(replay/"receipt.json",out/"current_replay_receipt.json")
    for p in ["subset_receipt.json","legacy_replay_receipt.json","MOCK_REVIEW_RESULT.md","FROZEN_REVIEW_GATE.md","subset_model_diagnostic.csv","subset_consensus_diagnostic.csv"]:
        shutil.copy2(v03/p,out/p)
    shutil.copy2(notes,out/"TECHNICAL_GATE.md")
    # Only final manuscript-support summaries; no new raw or uncertain biological rows.
    num=out/"numerical_evidence";num.mkdir()
    for p in v02.iterdir():
        if p.suffix==".csv" and p.name not in ["accepted_441_source_stores.csv","original_three_store_citations.csv"]:shutil.copy2(p,num/p.name)
        elif p.suffix==".md" or p.name in ["primary_roster.json","member_receipt.json","extra_artifacts.txt"]:shutil.copy2(p,num/p.name)
    doi=set(re.findall(r"10\.22033/ESGF/CMIP6\.\d+",m,re.I));assert len({x.lower() for x in doi})==81
    abstract=m.split("## Abstract")[1].split("Keywords:")[0].strip();body=m.split("## Introduction")[1].split("## References")[0]
    assert len(abstract.split())<=300 and len(body.split())<=8000
    assert len(list(out.glob("Fig*.png")))==len(list(out.glob("Fig*.svg")))==7
    for p in out.glob("Fig*.png"):
        with Image.open(p) as im:im.verify()
        ET.parse(p.with_suffix(".svg"))
    for v in ["16.781","15.083","49.432","9.62%","0.37%","−0.13‰"]:assert v in m
    rec=dict(status="AUTHOR_REVIEW_TECHNICAL_QA_PASS",revision="GCB v0.4",abstract_words=len(abstract.split()),main_body_words=len(body.split()),primary_models=27,members=49,formal_collection_dois=81,stores=441,current_replay_tables=len(rr["comparisons"]),figures=7,visual_review_original="performed locally; revised maps pending local readback",anonymous_full_replay="HOLD",rights="HOLD",authors_and_reviewers="HOLD",submission=False)
    (out/"QA.json").write_text(json.dumps(rec,indent=2))
    print("TECHNICAL_QA",json.dumps(rec))
if __name__=="__main__":run(*map(Path,sys.argv[1:9]))
