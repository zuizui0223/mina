"""Assemble the full directional author-review package from verified aggregates.
No raw climate grids, nest rows, tracking positions, or external submission.
Keep reference DOI identity and exact-source rights clearance distinct.
"""
import sys,json,shutil,hashlib,struct,re,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np,pandas as pd
ADD_ART=[
"Mahony, C. R., Cannon, A. J., Wang, T., & Aitken, S. N. (2017). A closer look at novel climates: new methods and insights at continental to landscape scales. Global Change Biology, 23, 3934–3955. https://doi.org/10.1111/gcb.13645",
"Mesgaran, M. B., Cousens, R. D., & Webber, B. L. (2014). Here be dragons: a tool for quantifying novelty due to covariate range and correlation change when projecting species distribution models. Diversity and Distributions, 20, 1147–1159. https://doi.org/10.1111/ddi.12209",
"Smith, J. A., Pozo Buil, M., Fiechter, J., Tommasi, D., & Jacox, M. G. (2022). Projected novelty in the climate envelope of the California Current at multiple spatial-temporal scales. PLOS Climate, 1, e0000022. https://doi.org/10.1371/journal.pclm.0000022",
"Hinke, J. T., Cossio, A. M., Goebel, M. E., Reiss, C. S., Trivelpiece, W. Z., & Watters, G. M. (2017). Identifying risk: concurrent overlap of the Antarctic krill fishery with krill-dependent predators in the Scotia Sea. PLOS ONE, 12, e0170132. https://doi.org/10.1371/journal.pone.0170132",
"Machado-Gaye, A. L., Manta, G., Braun, C., Menéndez-Blázquez, J., Raslan, M., Zaldúa, N., & Soutullo, Á. (2025). Divergent responses of Pygoscelis penguins to unfavourable weather conditions in the South Shetland Islands. Antarctic Science. https://doi.org/10.1017/S0954102025100291"]
ADD_DATA=["Kato, A., & Ropert-Coudert, Y. (2026). GPS data of Adélie penguin at Petrel Island, Antarctica, 2015–2023 [Data set]. data.InDoRES. https://doi.org/10.48579/PRO/SKYU5N"]
def copy(a,b):
    b.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(a,b)
def approx(a,b,tol=1e-7):assert abs(float(a)-float(b))<tol,(a,b)
def check_fig(svg,png):
    # Structural inspection, not a claim of visual inspection.
    root=ET.parse(svg).getroot()
    assert root.tag.endswith("}svg")
    with png.open("rb") as f:h=f.read(24)
    assert h[:8]==b"\x89PNG\r\n\x1a\n" and h[12:16]==b"IHDR"
    w,h=struct.unpack(">II",h[16:24]);assert w>600 and h>600
    return dict(svg_sha256=hashlib.sha256(svg.read_bytes()).hexdigest(),png_sha256=hashlib.sha256(png.read_bytes()).hexdigest(),width=w,height=h)
def main(src,old,joint,strict,fig,out):
    out.mkdir(exist_ok=True,parents=True)
    a=pd.read_csv(joint/"joint_ensemble_summary.csv");m=pd.read_csv(joint/"model_joint.csv")
    t=pd.read_csv(strict/"strict_joint_summaries.csv");c=pd.read_csv(strict/"strict_joint_contrasts.csv")
    assert len(a)==72 and len(m)==648 and len(t)==144 and len(c)==72
    assert json.loads((joint/"receipt.json").read_text())["n_models"]==27
    assert json.loads((strict/"receipt.json").read_text())["models"]==27
    assert json.loads((fig/"figure_receipt.json").read_text())["status"]=="RENDERED"
    assert json.loads((old/"review_v06_qa.json").read_text())["portable_aggregate_replay"]=="PASS"
    def row(d,**k):
        z=d
        for key,v in k.items():z=z[z[key]==v]
        assert len(z)==1,(k,len(z));return z.iloc[0]
    fixed=dict(period="2081-2100",multiplier=1.,weight="tile_model")
    result={}
    for cohort,expect in {"all":(21.228719911341967,44.272474493229974,12.426869501203527,25.486912197766143),"recorded":(13.618915895079475,31.68835821575041,10.803528803843403,26.199831363003584)}.items():
        l=row(a,cohort=cohort,scenario="ssp245",**fixed);h=row(a,cohort=cohort,scenario="ssp585",**fixed)
        vals=[100*l.compound_unmatched1000,100*h.compound_unmatched1000,100*l.minimal_unique_sst_upper__sss_lower,100*h.minimal_unique_sst_upper__sss_lower]
        for v,e in zip(vals,expect):approx(v,e)
        z=m[(m.cohort==cohort)&(m.period=="2081-2100")&(m.multiplier==1)]
        lo=z[z.scenario=="ssp245"].set_index("model");hi=z[z.scenario=="ssp585"].set_index("model")
        assert len(lo)==len(hi)==27 and set(lo.index)==set(hi.index)
        assert ((hi.compound_unmatched1000-lo.compound_unmatched1000)>0).all()
        assert ((hi.minimal_unique_sst_upper__sss_lower-lo.minimal_unique_sst_upper__sss_lower)>0).all()
        for cutoff,exp in zip((100,75),((24.051606805211764,24.31440250750747) if cohort=="all" else (19.07004075659915,19.225123910444314))):
            z=row(c,cohort=cohort,cutoff=cutoff,**fixed)
            approx(100*z.compound_unmatched1000_delta,exp)
            assert z.compound_unmatched1000_positive==27
        result[cohort]=dict(compound_unmatched_pct=vals[:2],unique_warming_freshening_pct=vals[2:],compound_recovery_pct=[100*l.compound_recovery_ratio,100*h.compound_recovery_ratio])
    assert (c.compound_unmatched1000_delta>0).all() and (c.minimal_unique_sst_upper__sss_lower_delta>0).all()
    keys=["cohort","period","cutoff","multiplier","weight"]
    l=t[t.scenario=="ssp245"].set_index(keys);h=t[t.scenario=="ssp585"].set_index(keys)
    assert len(l)==len(h)==72 and set(l.index)==set(h.index)
    assert ((h.compound_recovery_ratio-l.compound_recovery_ratio)<0).all()
    # Check the pre-existing exact radius replay, not an invented new radius estimate.
    rr=json.loads((old/"aggregate_replay/result/aggregate_replay_receipt.json").read_text())
    assert rr["status"]=="AGGREGATE_REPLAY_PASS"
    for k,e in (("all",163.9464787813),("recorded",187.2745731419)):
        approx(rr["checks"][k]["conditional_shift_km"],e,1e-6)
    manuscript=(src/"GCB_MAIN_TEXT_DIRECTIONAL_v03.md").read_text()
    assert all(x in manuscript for x in ("21.2%","44.3%","13.6%","31.7%","25.5%","26.2%","24.31","19.23","163.95 km","187.27 km","no response regression was fitted","not independent transfer validation"))
    # Preserve every checked v0.6 reference and append verified new sources.
    articles=(old/"ARTICLE_REFERENCES_v06.md").read_text().split("\n",1)[1].strip()
    datasets=(old/"DATASET_REFERENCES_v06.md").read_text().split("\n",1)[1].strip()
    refs=articles+"\n\n"+"\n\n".join(ADD_ART)
    data=datasets+"\n\n"+"\n\n".join(ADD_DATA)
    # Use the complete reference file in the actual manuscript instead of the
    # provisional reference-integration instructions in the repository draft.
    manuscript=manuscript.split("## Reference integration")[0].rstrip()+"\n\n## References\n\n"+refs+"\n\n## Dataset references\n\n"+data+"\n\nCMIP6 collection/store citations: see citations/CMIP6_RADIUS_DATA_REFERENCES.md and the exact source crosswalk. Author declarations and durable source access remain pending.\n"
    (out/"GCB_MAIN_TEXT_DIRECTIONAL_v03.md").write_text(manuscript,encoding="utf-8")
    (out/"ARTICLE_REFERENCES.md").write_text("# Article references\n\n"+refs+"\n",encoding="utf-8")
    (out/"DATASET_REFERENCES.md").write_text("# Dataset references\n\n"+data+"\n",encoding="utf-8")
    mapping={
      "Figure_1_recorded":(old/"figures","Figure_1_recorded"),
      "Figure_2_compound":(fig,"Fig2_compound_geography"),
      "Figure_3_signed":(fig,"Fig3_signed_patterns"),
      "Figure_S1_matching":(old/"figures","Figure_S1_matching_sensitivity"),
      "Figure_S2_full_coast":(old/"figures","Figure_S2_full_coast"),
      "Figure_S3_mapping":(fig,"FigS3_mapping_sensitivity"),
      "Figure_S4_recorded_blocks":(old/"figures","Figure_2_recorded_blocks")}
    checks={}
    for name,(folder,original) in mapping.items():
        for ext in ("svg","png"):copy(folder/(original+"."+ext),out/"figures"/(name+"."+ext))
        checks[name]=check_fig(out/"figures"/(name+".svg"),out/"figures"/(name+".png"))
    for x in fig.glob("*_source.csv"):copy(x,out/"figure_source"/x.name)
    for x in ("Fig3_model_contrasts_source.csv","Fig3_patterns_source.csv"):copy(fig/x,out/"figure_source"/x)
    for path in sorted((old/"citations").glob("*")):
        if path.is_file():copy(path,out/"citations"/path.name)
    copy(old/"reference_receipt_v06.json",out/"citations/reference_receipt_v06.json")
    # Aggregate-only reproducibility inputs. No block coordinates or tile records.
    for folder,names in ((joint,("joint_ensemble_summary.csv","joint_scenario_contrasts.csv","model_joint.csv","receipt.json")),(strict,("strict_joint_summaries.csv","strict_joint_contrasts.csv","cutoff_change_in_contrast.csv","receipt.json"))):
        lab="joint" if folder==joint else "strict"
        for name in names:copy(folder/name,out/"aggregate_replay"/lab/name)
    for x in (old/"aggregate_replay").rglob("*"):
        if x.is_file():copy(x,out/"aggregate_replay"/"radius"/x.relative_to(old/"aggregate_replay"))
    copy(src/"GCB_FIGURE_LEGENDS_DIRECTIONAL_v03.md",out/"GCB_FIGURE_LEGENDS.md")
    for x in ("GCB_ADVISOR_BRIEF_DIRECTIONAL_JA.md","GCB_INTERNAL_REVIEW_GATE_v03.md","render_directional_figures.py","build_directional_review_v03.py"):copy(src/x,out/x)
    for name in ("GCB_SOURCE_LICENCE_AUDIT_v05.md","GCB_REVIEW_README_v06.md"):
        copy(old/name,out/"source_rights"/name)
    receipts=src.parent.parent/"ecological_connection"
    for name in ("DIRECTIONAL_LOCAL_RESULT_20261204.md","DIRECTIONAL_JOINT_GEOGRAPHIC_RESULT_20261204.md","DIRECTIONAL_JOINT_STRICT75_RESULT_20261204.md"):
        # resolved by caller from the adjacent research tree
        copy(receipts/name,out/"evidence"/name)
    qa=dict(status="INTERNAL_AUTHOR_REVIEW_HOLD",headlines=result,n_sensitivity_pairs=72,figure_pairs=7,figure_file_checks=checks,visual_inspection="NOT_PERFORMED",reference_scope="Prior v0.6 checked bibliography plus five new article DOI entries and one dataset DOI entry; exact editions and rights not cleared.",raw_data_included=False,source_rights="HOLD",reviewer_access="HOLD",author_approval="HOLD",submitted=False)
    (out/"review_qa.json").write_text(json.dumps(qa,indent=2,allow_nan=False))
    print("DIRECTIONAL_REVIEW_QA",json.dumps(qa,allow_nan=False),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:7]))
