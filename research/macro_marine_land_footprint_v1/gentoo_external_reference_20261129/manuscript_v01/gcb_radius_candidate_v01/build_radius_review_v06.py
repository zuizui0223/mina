"""Build a bounded, portable internal author-review package from pinned outputs.
No new climate search. No raw tracks, nest rows, native grids, or release authority.
Three DOI lookups rate-limited in Crossref were checked via publisher/public catalogues.
"""
import sys,json,shutil
from pathlib import Path
from audit_radius_references import ARTICLES, DATA, fmt, norm
from replay_radius_headlines import main as replay
def people(*pairs):
    return [{"family":f,"given":g,"name":""} for f,g in pairs]
FALLBACK={
"10.1038/s41598-021-94872-4":dict(title="Novel and disappearing climates in the global surface ocean from 1800 to 2100",authors=people(("Lotterhos","Katie E."),("Láruson","Áki J."),("Jiang","Li-Qing")),citation_year=2021,journal="Scientific Reports",volume="11",issue="",pages="15535",sources=["https://www.nature.com/articles/s41598-021-94872-4","https://pubmed.ncbi.nlm.nih.gov/34446758/"]),
"10.1093/biosci/biaf031":dict(title="Spatial climate analogs in climate change research, impact assessment, and decision-making",authors=people(("Yegorova","Svetlana V."),("Dobrowski","Solomon Z."),("Yung","Laurie"),("Parks","Sean A."),("Bocinsky","R. Kyle"),("Davis","Kimberley T."),("Littlefield","Caitlin"),("Maneta","Marco P."),("Wyborn","Carina"),("Wurster","Patrick"),("Rank","Robin"),("Brinkerhoff","Douglas"),("Colligan","Thomas")),citation_year=2025,journal="BioScience",volume="75",issue="",pages="362–378",sources=["https://doi.org/10.1093/biosci/biaf031","https://research.fs.usda.gov/treesearch/69387"]),
"10.1016/j.gloplacha.2026.105518":dict(title="Climate-driven degradation of marine foraging habitats for Adélie penguins in the Antarctic Peninsula",authors=people(("Liu","Hongwei"),("Yang","Lianjiao"),("Gao","Yuesong"),("Yue","Fange"),("Xie","Zhouqing")),citation_year=2026,journal="Global and Planetary Change",volume="263",issue="",pages="105518",sources=["https://www.sciencedirect.com/science/article/pii/S0921818126002390","https://vufind2.lib.aegean.gr/EDS/Search?lookfor=%22Xie%2C+Zhouqing%22&type=AU","https://jglobal.jst.go.jp/en/detail?JGLOBAL_ID=202602262722667723"])
}
def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,dst)
def main(src,prior,ref,full,strict,readback,audit,out):
    out.mkdir(parents=True,exist_ok=True)
    rows=json.loads((ref/"reference_registry_receipt.json").read_text())
    assert len(rows)==20 and len({r["doi"].lower() for r in rows})==20
    holds={r["doi"] for r in rows if r["status"]=="HOLD"}
    assert holds==set(FALLBACK),holds
    assert all(r["kind"]=="article" for r in rows if r["status"]=="HOLD")
    for r in rows:
        if r["doi"] in FALLBACK:
            # Original failure preserved; never fabricate a Crossref record or hash.
            r["original_registry_hold"]=r["errors"]
            r.update(FALLBACK[r["doi"]])
            r["status"]="PUBLISHER_CATALOGUE_VERIFIED"
            r["registry"]="Publisher/public catalogue manual readback"
    article=[r for r in rows if r["kind"]=="article"]
    datasets=[r for r in rows if r["kind"]=="dataset"]
    assert len(article)==12 and len(datasets)==8
    assert {r["doi"] for r in article}=={d for _,_,d in ARTICLES}
    assert {r["doi"] for r in datasets}=={d for _,d in DATA}
    for r in article:
        expected=next((a,y) for a,y,d in ARTICLES if d==r["doi"])
        assert norm(r["authors"][0]["family"] or r["authors"][0]["name"])==norm(expected[0])
        assert r["citation_year"]==expected[1]
    assert all(r["status"]=="VERIFIED_METADATA" for r in datasets)
    # Preserve the registry/publisher distinction in both human and machine receipts.
    def sortkey(r):return norm(r["authors"][0]["family"] or r["authors"][0]["name"])
    article_lines=[fmt(r) for r in sorted(article,key=sortkey)]
    data_lines=[fmt(r) for r in sorted(datasets,key=sortkey)]
    (out/"ARTICLE_REFERENCES_v06.md").write_text("# Article references\n\n"+"\n\n".join(article_lines)+"\n",encoding="utf-8")
    (out/"DATASET_REFERENCES_v06.md").write_text("# Dataset DOI references\n\n"+"\n\n".join(data_lines)+"\n\nMAPPPD v5.0 edition and exact EN4 version, bias correction and access record remain source-specific checks. See the access gate and separate CMIP6 collection references.\n",encoding="utf-8")
    (out/"reference_receipt_v06.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    m=(src/"GCB_MAIN_TEXT_RADIUS_v05.md").read_text()
    assert "author-review candidate v0.5" in m
    m=m.replace("author-review candidate v0.5","author-review candidate v0.6")
    m=m.replace("Bibliographic and source-rights checks remain open.","Article and dataset DOI metadata have been checked; exact non-DOI source editions, attribution and source-rights checks remain open.")
    m=m.replace("strictly positive eligible contemporary MAPPPD breeding record","strictly positive eligible contemporary MAPPPD breeding record (MAPPPD framework: Humphries et al., 2017; frozen v5.0 release)")
    m=m.replace("The full bibliography, source rights, author approval and complete anonymous replay are not cleared;","The article and dataset DOI bibliography is supplied below; exact MAPPPD/EN4 source-edition credits, source rights, author approval and complete anonymous replay are not cleared;")
    m+="\n\n## References\n\n"+"\n\n".join(article_lines)+"\n\n## Dataset references\n\n"+"\n\n".join(data_lines)+"\n\nCMIP6 experiment-collection citations: see citations/CMIP6_RADIUS_DATA_REFERENCES.md and the exact 243-store crosswalk. MAPPPD v5.0 and EN4 exact edition/access credits remain to be reconciled before submission.\n"
    (out/"GCB_MAIN_TEXT_RADIUS_v06.md").write_text(m,encoding="utf-8")
    for p in sorted((prior/"figures").iterdir()):
        assert p.suffix in (".png",".svg")
        copy(p,out/"figures"/p.name)
    assert len(list((out/"figures").iterdir()))==8
    for name in ("CMIP6_RADIUS_243_STORE_CROSSWALK.csv","CMIP6_RADIUS_81_COLLECTION_CITATIONS.csv","CMIP6_RADIUS_DATA_REFERENCES.md","citation_reconciliation.json"):
        copy(prior/"citations"/name,out/"citations"/name)
    for name in ("GCB_FIGURE_LEGENDS_RADIUS_v04.md","GCB_EVIDENCE_LEDGER_RADIUS_v05.md","GCB_SOURCE_LICENCE_AUDIT_v05.md","GCB_DECISION_RADIUS_v05.md","GCB_REVIEW_README_v06.md"):
        copy(src/name,out/name)
    # Internal portable aggregate-only replay, not a redistributable native-input archive.
    rr=out/"aggregate_replay"
    copy(src/"replay_radius_headlines.py",rr/"replay_radius_headlines.py")
    copy(full/"model_transitions.csv",rr/"full/model_transitions.csv")
    copy(strict/"model_mapping_conditional.csv",rr/"strict/model_mapping_conditional.csv")
    copy(readback/"final_readback.json",rr/"readback/final_readback.json")
    replay(rr/"full",rr/"strict",rr/"readback",rr/"result")
    old=json.loads((audit/"aggregate_replay_receipt.json").read_text())
    new=json.loads((rr/"result/aggregate_replay_receipt.json").read_text())
    assert old==new,"Portable replay differs from verified result"
    qa=dict(status="INTERNAL_AUTHOR_REVIEW_HOLD",article_registry=9,article_publisher_catalogue=3,dataset_doi_metadata=8,cmip6_collections=81,cmip6_stores=243,figure_pairs=4,portable_aggregate_replay="PASS",raw_data_included=False,anonymous_access="HOLD",source_rights="HOLD",submission=False)
    (out/"review_v06_qa.json").write_text(json.dumps(qa,indent=2)+"\n")
    print("V06_REVIEW_QA",json.dumps(qa),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:9]))
