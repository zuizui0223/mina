"""Rebuild v0.4 from exact pinned aggregate artifacts; no biological or native-field rerun."""
import csv, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path
import cairosvg

src, old, reg, out = map(Path, sys.argv[1:])
assert not out.exists()
shutil.copytree(old, out)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
# Preserve old evidence and provenance, never mislabel old manuscript.
prior=out/"prior_v03"
prior.mkdir()
for name in ("GCB_MAIN_TEXT_DIRECTIONAL_v03.md","GCB_FIGURE_LEGENDS.md","GCB_INTERNAL_REVIEW_GATE_v03.md","GCB_ADVISOR_BRIEF_DIRECTIONAL_JA.md","review_qa.json","SHA256SUMS"):
    (out/name).rename(prior/name)
for name in ("GCB_MAIN_TEXT_DIRECTIONAL_v04.md","GCB_FIGURE_LEGENDS_DIRECTIONAL_v04.md","GCB_INTERNAL_REVIEW_GATE_v04.md","GCB_EDITORIAL_FIT_AUDIT_20261204.md","build_directional_review_v04.py","render_regional_figure4.mjs"):
    shutil.copy2(src/name,out/name)
# Reconcile Figure 4 source against aggregate, not merely internal identities.
with (reg/"region_summary.csv").open() as f: data=list(csv.DictReader(f))
with (src/"figure4_regional_source.csv").open() as f: rows=list(csv.DictReader(f))
assert len(rows)==9
fields={"sic":"sic_only_avail","ts":"ts_only_avail","joint":"strict_avail","sic_no_ts":"missing_ts_only","separate":"separate_no_joint","ts_no_sic":"missing_sic_only","neither":"missing_both"}
errors=[]
for r in rows:
    matched=[x for x in data if all(x[k]==r[k] for k in ("cohort","region","scenario")) and x["period"]=="2081-2100" and float(x["multiplier"])==1 and x["weight"]=="tile_model"]
    assert len(matched)==1
    x=matched[0]
    for k,v in fields.items():
        errors.append(abs(float(r[k])-float(x[("local_" if r["radius_km"]=="100" else "")+v])))
assert max(errors)<=5.1e-9, max(errors)
shutil.copy2(src/"figure4_regional_source.csv",out/"figure_source/figure4_regional_source.csv")
svg=out/"figures/Figure_4_regional.svg"
subprocess.run(["node",str(src/"render_regional_figure4.mjs"),str(src/"figure4_regional_source.csv"),str(svg)],check=True)
assert svg.read_bytes()==(src/"Figure4_regional.svg").read_bytes()
cairosvg.svg2png(url=str(svg),write_to=str(svg.with_suffix(".png")),output_width=2360,output_height=1540)
for name in ("KRUMHARDT_REGION_COMPARISON_GATE_20261204.md","KRUMHARDT_REGION_RESULT_20261204.md","KRUMHARDT_REGION_SENSITIVITY_20261204.md"):
    shutil.copy2(src.parent.parent/"ecological_connection"/name,out/"evidence"/name)
shutil.copytree(reg,out/"aggregate_replay/regional")
# Produce an integrated reading copy: replace the development-only reference note
# with inherited full article/dataset references, adding the regional code DOI.
main=(src/"GCB_MAIN_TEXT_DIRECTIONAL_v04.md").read_text()
assert "## Reference integration" in main
body=main.split("## Reference integration",1)[0].rstrip()
refs=(out/"ARTICLE_REFERENCES.md").read_text().replace("# Article references","## References",1)
refs=re.sub(r"\s*<i>(.*?)</i>\s*",r" \1 ",refs,flags=re.S)
datasets=(out/"DATASET_REFERENCES.md").read_text().replace("# Dataset references","## Dataset references",1)
datasets += "\nKrumhardt et al. (2026). Public analysis code for the seven ocean-region boxes. Zenodo. https://doi.org/10.5281/zenodo.17603745\n"
(out/"GCB_MAIN_TEXT_DIRECTIONAL_v04_REVIEW.md").write_text(body+"\n\n"+refs+"\n\n"+datasets+"\n\nFull CMIP6 collection references and store crosswalk are in citations/. Authorship, exact source editions and reuse/access permissions remain to be confirmed. Internal author review only.\n")
# The article list contains the published Krumhardt reference already.
assert refs.count("10.1038/s41558-026-02561-9")==1
leg=(out/"GCB_FIGURE_LEGENDS_DIRECTIONAL_v04.md").read_text()
assert re.findall(r"\*\*Figure (\S+)\.",leg)==["1","2","3","4","S1","S2","S3","S4"]
for f in (old/"figures").iterdir():
    assert digest(f)==digest(out/"figures"/f.name)
assert len(list((out/"figures").glob("*.svg")))==8
assert len(list((out/"figures").glob("*.png")))==8
receipt={"status":"INTERNAL_AUTHOR_REVIEW_HOLD","source_v03_artifact":15789762377,"regional_artifact":15813123228,"figure4_source_rows":len(rows),"max_figure4_source_error":max(errors),"figure4_svg_sha256":digest(svg),"retained_figure_bytes_unchanged":True,"figure_pairs":8,"reference_assembly":"Inherited article and dataset lists, with regional code DOI; exact rights and source editions remain open","limits":"No biological response validation; no submission; not a native climate-field rerun."}
(out/"review_qa_v04.json").write_text(json.dumps(receipt,indent=2)+"\n")
(out/"README.md").write_text("# GCB directional v0.4 — internal review only\n\nRead GCB_MAIN_TEXT_DIRECTIONAL_v04_REVIEW.md with GCB_FIGURE_LEGENDS_DIRECTIONAL_v04.md and figures/. Figures 1–4 are main; S1–S4 supplementary. The source manuscript is retained separately. Old source package documents are under prior_v03, inherited evidence and source-rights material are retained, and regional aggregate data are under aggregate_replay/regional. Not a submission package; do not redistribute underlying source data or imply licence/author approval.\n")
files=sorted(f for f in out.rglob("*") if f.is_file() and f!=out/"SHA256SUMS")
(out/"SHA256SUMS").write_text("".join(f"{digest(f)}  {f.relative_to(out).as_posix()}\n" for f in files))
print(json.dumps(receipt))
