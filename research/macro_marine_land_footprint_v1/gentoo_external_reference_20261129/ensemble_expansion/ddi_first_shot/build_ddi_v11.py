"""DDI v0.11: reframe verified GCB v0.4, no new outcome fitting.
Inputs are checksum-verified by the workflow. Outputs are local author-review material,
not a public data deposit or a complete anonymous replay package."""
import argparse, json, re, hashlib, shutil, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
from xml.etree import ElementTree as ET

TITLE="Marine climate novelty at Antarctic penguin breeding coasts: continental agreement and local uncertainty"
RUNNING="Marine exposure at penguin coasts"
KEYWORDS="Antarctic coast, breeding geography, climate novelty, coastal polynyas, conservation biogeography, marine exposure, penguins"
E="primary_tile_periods.csv"
def require(t,a,b):
    assert t.count(a)==1,(a,t.count(a))
    return t.replace(a,b)
def section(t,heading):
    p=re.search(r"^"+re.escape(heading)+r"\n",t,re.M)
    assert p,heading
    rank=len(heading)-len(heading.lstrip("#"))
    end=re.search(r"^#{1,"+str(rank)+r"} ",t[p.end():],re.M)
    return t[p.end():p.end()+(end.start() if end else len(t)-p.end())].strip()
def paras(t):
    return t.strip().split("\n\n")
def labels(t):
    # Old GCB numbering -> DDI geographic-first numbering.
    mp={1:5,2:1,3:2,4:3,5:4}
    t=re.sub(r"Fig\. ([1-5])(?=[a-z),.;\s]|$)",lambda m:"Fig. "+str(mp[int(m.group(1))]),t)
    return t.replace("Fig. S1","Fig. S3.1").replace("Fig. S2","Fig. S3.2")
def write(path,t):path.write_text(t.strip()+"\n",encoding="utf-8")
def monitor(v04,framezip):
    assert hashlib.sha256(framezip.read_bytes()).hexdigest()=="13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060"
    with zipfile.ZipFile(framezip) as z:
        assert z.testzip() is None
        f=pd.read_csv(z.open("opportunity_tiles.csv")).query("band_km==5")
    s=pd.read_csv(v04/"numerical_evidence"/E).query("period=='2081-2100' and common").merge(f[["tile","block","recorded_ADPE","recorded_CHPE","recorded_GEPE"]],on="tile",validate="one_to_one")
    assert len(s)==1362 and s.block.nunique()==55
    a=s.model_frac_245>=.8-1e-12;b=s.model_frac_585>=.8-1e-12
    s["stratum"]=np.select([a&b,~a&b,a&~b],["both","high_only","moderate_only"],default="neither")
    s["recorded"]=s[["recorded_ADPE","recorded_CHPE","recorded_GEPE"]].any(axis=1)
    s["unclipped"]=~s.clipped_any_period
    s["zero_both"]=(s.model_frac_245<=1e-12)&(s.model_frac_585<=1e-12)
    s["earlier_agreed"]=s.earlier_frac>=.8-1e-12
    rows=[]
    for cohort,g in [("all_coast",s),("recorded",s[s.recorded])]:
        for cat in ["both","high_only","moderate_only","neither"]:
            t=g[g.stratum==cat]
            rows.append(dict(cohort=cohort,stratum=cat,tiles=len(t),blocks=t.block.nunique(),unclipped=int(t.unclipped.sum()),zero_both=int(t.zero_both.sum()),earlier_agreed=int(t.earlier_agreed.sum()),ADPE=int(t.recorded_ADPE.sum()),CHPE=int(t.recorded_CHPE.sum()),GEPE=int(t.recorded_GEPE.sum())))
    d=pd.DataFrame(rows)
    p=pd.read_csv(v04/"numerical_evidence"/"paired_period_summary.csv")
    for cohort,old in [("all_coast","all_coast"),("recorded","recorded_any")]:
        q=p.query("roster=='expanded_common' and mode=='held_block' and q==.95 and agreement==.8 and weighting=='model_equal' and period=='2081-2100' and scope=='complete' and cohort==@old")
        assert len(q)==1
        t=d[d.cohort==cohort].set_index("stratum")
        assert t.tiles.tolist()==q[["shared_n_flag","high_only_n_flag","moderate_only_n_flag","neither_agreed_n_flag"]].iloc[0].tolist()
    t=d[d.cohort=="recorded"]
    assert t.tiles.tolist()==[56,21,0,31] and t.unclipped.tolist()==[1,0,0,13]
    assert t.zero_both.tolist()==[0,0,0,2] and t.blocks.tolist()==[7,4,0,6]
    return d

def run(v04,v10,framezip,decision,out):
    review=out/"review_format";author=out/"author_only"
    review.mkdir(parents=True,exist_ok=True);author.mkdir(parents=True,exist_ok=True)
    old=(v04/"GCB_MAIN_TEXT_v04.md").read_text()
    ddi=(v10/"DDI_MAIN_TEXT_v10.md").read_text()
    si=(v04/"GCB_SUPPORTING_INFORMATION_v04.md").read_text()
    strata=monitor(v04,framezip)
    strata.to_csv(review/"Table1_monitoring_strata.csv",index=False)
    table="""**Table 1.** Descriptive environmental monitoring strata for recorded Antarctic penguin breeding geography, late century (2081–2100). Primary held-block historical Q95, at least 22 of 27 models agreeing on joint novelty. Tiles, not colonies or populations, are the units. Species labels overlap; blocks may be shared across strata. Unclipped means neither scenario required SIC clipping in any of the 27 models for the late period. Zero flags means all 27 models unflagged in both scenarios, not demonstrated safety.

| Agreement stratum | Recorded tiles | Blocks | Adélie | Chinstrap | Gentoo | Unclipped | Zero flags in both |
|---|---:|---:|---:|---:|---:|---:|---:|
"""
    cats={"both":"Both scenarios","high_only":"SSP5-8.5 only","moderate_only":"SSP2-4.5 only","neither":"Neither reaches 80%"}
    for t in strata.query("cohort=='recorded'").itertuples():
        table+="| "+cats[t.stratum]+" | "+" | ".join(str(getattr(t,k)) for k in ["tiles","blocks","ADPE","CHPE","GEPE","unclipped","zero_both"])+" |\n"
    abstract="""**Aim:** To distinguish the geography and extent of marine climate exposure from location-specific predictions at Antarctic penguin breeding landscapes, and evaluate how this distinction can inform conservation monitoring.

**Location:** Antarctic coasts at or south of 60°S.

**Methods:** We combined fixed mapped coastal rock, breeding records, satellite-derived polynyas and oceanographic observations with 27 Coupled Model Intercomparison Project Phase 6 (CMIP6) models. We classified multivariate marine novelty against a fixed historical coastal reference and compared two emissions pathways, retaining at least 80% model agreement and nested 49-member sensitivity. A historical optical isotope-proxy reanalysis provided separate ecological context.

**Results:** On 1,362 common coastal tiles, late-century agreed novelty covered 32.7% versus 49.4% of mapped rock under SSP2-4.5 versus SSP5-8.5. All 27 model-specific area differences were positive; the nested-member difference was 15.1 percentage points. By 2096, cumulative agreed onset comprised 409 versus 675 tiles, yet no tile met 80% paired-model agreement on a delay of at least five years. Of 108 recorded breeding tiles, 56 reached agreement under both pathways, 21 only under high emissions, and 31 under neither; all 21 high-only tiles required sea-ice clipping in at least one model–scenario field. A median 27.2% of tiles was jointly flagged but not flagged by a separately calibrated sea-ice-only criterion; uniquely three-variable agreement was absent. Historical polynya fractions were poorly represented by conventional linear descriptors, and a modest Adélie (Pygoscelis adeliae) optical-proxy association remained after adjustment.

**Main conclusions:** Continental scenario contrasts persist despite uncertain local exposure and biological response. The fixed landscape framework identifies candidate sampling strata, not validated refugia, susceptibility rankings or demographic forecasts."""
    intro="""Marine and terrestrial conservation planning for central-place breeders needs to distinguish where organisms reproduce from where they encounter a changing environment. A colony can remain in the same place while the marine climate around it changes; conversely, a species can gain potential habitat elsewhere while existing colonies face unfamiliar conditions. This distinction is particularly important for Antarctic penguins, whose breeding geography, phenology and abundance respond to multiple aspects of marine and terrestrial environments (Southwell et al., 2015; Cimino et al., 2016; Iles et al., 2020; Sojitra et al., 2024; Juarez Martinez et al., 2026). Fixed breeding landscapes therefore provide a useful geographic denominator for assessing exposure, distinct from predicting future suitability, accessible nesting land or population change.

Climate novelty measures the distance between projected conditions and a specified historical environmental reference (Williams et al., 2007; Mesgaran et al., 2014; Lotterhos et al., 2021). Existing Antarctic studies estimate changes in breeding habitat suitability (Cimino et al., 2016), colonisation following glacial retreat (Cimino et al., 2026) and the emergence of climate signals in Antarctic ecosystems (Krumhardt et al., 2026). Ramírez et al. (2026) combine joint species distribution modelling for 12 penguins with marine protected-area optimisation. Such work addresses potential shifts in favourable habitats and management coverage. Our question instead concerns how projected marine conditions overlap a fixed coastal and breeding inventory, and whether agreement on a continental exposure contrast translates into agreement at the same breeding locations. We use a spatially calibrated novelty threshold rather than a new suitability model or a temporal signal-to-noise emergence method (Henson et al., 2017).

Sea ice is one descriptor of the marine context. Coastal polynyas shape seasonal access and production, but their geographic and temporal characteristics need not be represented by average sea-ice concentration. Previous work relates polynya productivity and colony geography to Adélie penguins, with mixed evidence for demographic effects (Arrigo & van Dijken, 2003; Southwell et al., 2015; Santora et al., 2020). Daily satellite tracking extends the range of measurable polynya descriptors (Lin et al., 2024; Duffy et al., 2024); detection also depends on resolution, threshold and product (Landrum et al., 2026). We therefore assess a specified coastal-polynya fraction on its own historical support, not physical independence from sea ice. We separately reanalyse the optical nitrogen-isotope observations of Youngflesh et al. (2026) to describe a limited ecological association with preceding winter conditions.

We ask three questions. First, how do the extent and timing of future marine novelty differ across pathways on a fixed Antarctic coastal inventory, and how sensitive are those differences to model selection, environmental descriptors and spatial support? Second, how does exposure overlap recorded breeding geography, and to what extent does continental agreement yield location-specific agreement suitable for designing further surveys? Third, what historical environmental information and ecological context are supplied by mapped coastal polynyas? The historical association and future projection have distinct estimands. We retain unsuccessful prey, reproductive and demographic checks, and evaluate a geographic monitoring framework rather than a causal prediction of biodiversity loss."""
    # Reuse verified technical sections rather than silently changing estimands.
    coast=section(old,"### Coastal frame and historical measurements")
    coast=require(coast,"Multiple species can share a tile.","Multiple labels can share a tile. Focal source-record labels correspond to Adélie penguin (Pygoscelis adeliae (Hombron & Jacquinot, 1841)), chinstrap penguin (Pygoscelis antarcticus (J. R. Forster, 1781)) and gentoo penguin (Pygoscelis papua (J. R. Forster, 1781), sensu lato as recorded in the source). Gentoo records are retained under the source's operational taxon label; no newly proposed species split is inferred from these counts.")
    future=section(old,"### Conditional future marine fields")
    novel=section(old,"### Multivariate novelty")
    paired=section(old,"### Paired scenario exposure and timing")
    land=section(old,"### Terrestrial and recorded-breeding exposure")
    land+="\n\nFor a descriptive monitoring summary, we partition recorded tiles into four mutually exclusive classes using the already calculated late-period agreement flags: both scenarios, high only, moderate only, and neither reaches 80%. We report counts, geographic blocks, overlapping taxon labels, paired unclipped support and the number with zero model flags in both scenarios. No new selection or risk score is fitted (Table 1; Appendix S4)."
    seasonal="""We used separate historical seasonal panels, not a mediation model (Appendices S5–S7). Coastal P100 and subsequent December–February open water (100 minus SIC) were compared on 19,825 tile-seasons with tile and year effects and winter marine covariates. Satellite-derived estimated primary production (DbPM; Chen & Huang, 2026) used distinct original-support and reconstructed products. The optical-proxy panel reanalysed published guano reflectance and calibration observations (Youngflesh et al., 2026; Youngflesh, 2025), with colony and region-by-season effects, preceding June–October P100, summer SIC/SSS/SST and image timing. Added colony-centred summer open water and estimated primary production were compared on the identical 399 colony-seasons at 78 colonies in eight informative regions; estimates and 95% region-deletion intervals use the archived CV3 procedure with t(7). The full baseline had 439 records at 85 sites; we assessed original-NPP and stricter native-cell support separately. KRILLBASE exact-date repeated tile-season comparisons used preceding winter P100, winter marine descriptors, tile and year effects; response was log(1 + mean standardised density) (Atkinson et al., 2017). The Palmer mirror is partly overlapping and not independent confirmation.

Earlier retrospective gentoo analogue and repeated nest-trend tests, independent Adélie census cases and a metadata-only audit of independent reproductive data are described in Appendix S7. No new breeding-success association was fitted because comparable repeated regional support was insufficient.

AI-assisted work disclosure (author-review draft, subject to author confirmation): OpenAI ChatGPT assisted literature identification, analytical code development, source and workflow audits, interpretation drafts and manuscript preparation under researcher direction. The authors must independently verify the sources, code, results and manuscript and accept responsibility before submission. AI tools are not authors."""
    hist=labels(section(old,"### 3. Conventional marine descriptors capture little of the spatial polynya variation"))
    obs=labels(section(old,"### 4. Historical spatial agreement and complementary novelty classifications"))
    ex=paras(labels(section(old,"### 5. Extent and aggregate timing of coastal novelty depend on emissions pathways")));assert len(ex)==3
    rec=paras(labels(section(old,"### 6. Recorded breeding geography and limits of local timing")));assert len(rec)==2
    # Reposition the nested area and timing sensitivity while retaining all main endpoints.
    extent=ex[0]+"\n\nNested weighting of 49 members on the same 1,362 tiles retained late exposure of 34.309% versus 49.392% (+15.083 percentage points); 48 members excluding the extra p-variant yielded 34.353% versus 49.318% (+14.966). The 49-member net remained positive across 48 designs (+7.466 to +30.390 points) and on the selected paired-period-unclipped subset (+1.359 to +45.217; 361 tiles)."
    recorded=rec[0]+"\n\nThe 56 tiles reaching late agreement in both pathways span seven geographic blocks. The 21 high-only tiles span four blocks; none belongs to the common paired-period-unclipped support. The 31 tiles in neither-agreed class span six blocks, and only two have zero novelty flags in both pathways. There are no moderate-only tiles. Among these 108 recorded tiles, only 14 (all Adélie) remain when every model–scenario field must be unclipped; 13 belong to the neither-agreed class and one to the both-agreed class (Table 1). The classification is conditional, not a census of colony risk."
    timing=ex[1]+"\n\n"+rec[1]+"\n\nNested 49-member cumulative agreed onset by 2096 was 419 versus 667 coastal tiles (48-member sensitivity: 422 versus 662). Paired earlier onset reached 80% nested weight at nine coastal and two recorded tiles; no location supported at least five years delay. The continental contrast survives while site-specific timing does not."
    bio=labels(section(old,"### 1. A winter marine descriptor retains an optical food-web association"))
    context=labels(section(old,"### 2. Coastal seasonal associations do not establish a colony-scale pathway"))
    failure=section(old,"### 7. Demographic validation and independent reproductive support remain insufficient")
    # Keep ecological context after the geographic results.
    discussion="""### Continental exposure and local uncertainty
The principal biogeographic finding is the distinction between a consistent continental scenario contrast and uncertain local classification and timing. Expansion from three to 27 model IDs preserves the direction and approximate extent of late-century exposure, despite model-family dependence and incomplete within-model sampling. It largely removes agreement on paired local delay. Thus an aggregate difference in the number or area of affected landscapes does not imply that the same sites experience a predictable delay. This distinction applies to central-place breeders whose current breeding geography is spatially constrained but whose foraging environment may change.

The restricted spatial reference and fixed terrestrial denominator distinguish our estimates from projected suitable-habitat redistributions (Cimino et al., 2016; Ramírez et al., 2026) and emergence of forced signals above temporal variability (Henson et al., 2017; Krumhardt et al., 2026). The mapped rock is neither future available land nor nesting capacity (Lee et al., 2017); the threshold does not identify a physiological limit or absence of analogues elsewhere in the Southern Ocean. The approximate surface-area sensitivity does not replace exact equal-area polygon integration. Recorded chinstrap and gentoo landscapes show higher agreed exposure than the recorded Adélie range under the primary design, but common-region support is sparse and the unclipped subset lacks both taxa. These contrasts are geographic, not intrinsic susceptibility rankings.

### Environmental representation and ecological context
Joint climate novelty within sampled marginal ranges is an established diagnostic (Williams et al., 2007; Mesgaran et al., 2014; Lotterhos et al., 2021). Although separately calibrated scalar criteria omit many joint flags, the all-subset comparison shows that the median joint-only share relative to the union of all two-variable criteria is small and no tile has strong same-model agreement on a uniquely three-axis flag. Different union baseline rates prevent interpreting this as matched classification accuracy. We do not claim exactly three predictors are required. Model agreement also cannot remove common physical biases: historical Antarctic sea-ice errors (Roach et al., 2020), our weak historical decade-change agreement, coarse ocean cells, anomaly addition and clipping all limit local inference.

Mapped polynya fractions are complementary to conventional linear marine descriptors at the sampled historical scale. Earlier studies already relate polynyas to colony environments (Arrigo & van Dijken, 2003; Santora et al., 2020); product and aggregation differences can affect the apparent nonredundancy (Landrum et al., 2026). The optical association is a modest extension of the observations analysed by Youngflesh et al. (2026), with limited identifying variation and concentration of information in one region. Neither independent prey/diet measurements nor an adequate reproductive panel establish a causal link. The coastal association with subsequent open water did not transfer precisely to colony support. We do not treat winter polynyas as future refugia or project future polynya dynamics, vegetation or demographic change.

### Conservation implications
The four late-period agreement strata (Table 1) are a practical way to select contrasting monitoring contexts rather than prioritise protection. In the 56 both-agreed tiles, repeated marine and demographic measurements could assess responses under conditions projected as unfamiliar in both pathways. In the 21 high-only tiles, the primary scenario classification suggests a contrast worth testing, but all fail the paired unclipped criterion; this group calls particularly for independent local ice observations before using the projection in management. The 31 neither-agreed tiles include both disagreement and low flags, not established safe sites; only two have zero model flags under both scenarios. Retaining sites from all three nonempty strata, including places where projections disagree, is more defensible than sampling only the highest model-agreement values.

Within comparable geographic blocks, surveys should measure actual foraging access, breeding success, diet and accessible land, and distinguish change in environmental context from redistribution of breeding activity. Broad-area scenario comparisons can contextualise mitigation, but neither the fraction of mapped rock nor a threshold crossing is a population forecast, conservation target or guaranteed adaptation period. Further evaluation would require independent biological measures, adequate common-region support, observation-model scale alignment and explicit habitat-use information. The transferable lesson for conservation biogeography is to distinguish extent of exposure, agreement on location-specific changes, and biological vulnerability, with a fixed denominator and explicit support checks. This is an environmental monitoring design hypothesis, not a tested universal prioritisation method."""
    refs=section(old,"## References")
    # All collection citations retain full DOI and exact variable-store crosswalk.
    assert len(set(x.lower() for x in re.findall(r"10\.22033/ESGF/CMIP6\.\d+",refs,re.I)))==81
    availability="""[AUTHOR HOLD — not for submission until resolved.] Exact source versions, code and derived panels are identified in the data inventory. The expanded 27-model, nested-member and all-subset calculations were freshly replayed from extracted annual native inputs, with all 13 tables matching at the frozen numerical tolerances. All 81 experiment-level ESGF collections and 441 exact stores are cited and crosswalked. The retired NOAA/NSIDC G02202 v4-derived mixed optical panel and Palmer mirror-containing tables remain under controlled author access pending confirmation of sharing terms. The earlier anonymous-format historical archive has not itself been strictly replayed. No anonymous repository URL or data DOI has yet been secured. Prior to submission, provide a verified anonymous, non-institutional access link to the underlying data and code, or identify a specific exception agreed in advance by a Senior Editor; a request-only statement is not sufficient. No unrestricted availability is claimed."""
    # Reorder figures; use all five main figures, two supplementary. No numerical plot redesign.
    caps=section(old,"## Figure legends").split("\n\n")
    assert len(caps)==5
    mapping={1:2,2:3,3:4,4:5,5:1}
    newcaps=[]
    for n,o in mapping.items():
        cap=require(caps[o-1],f"**Figure {o}.**",f"**Figure {n}.**")
        if n in [2,3,4]:cap+=" Map display: Antarctic coastal tile centres in EPSG:6932 (equal-area); scale bar represents 1,000 km eastward at 70°S (distances vary with latitude and direction)."
        if n==1:cap+=" Taxon names follow source-record labels."
        newcaps.append(cap)
    main="\n\n".join(["# "+TITLE,"Running title: "+RUNNING,"## Abstract\n"+abstract,"Keywords: "+KEYWORDS,"## Introduction\n"+intro,"## Methods\n### Coastal frame and historical measurements\n"+coast,"### Conditional future marine fields\n"+future,"### Multivariate novelty\n"+novel,"### Paired scenario exposure and timing\n"+paired,"### Terrestrial and recorded-breeding exposure\n"+land,"### Historical ecological context\n"+seasonal,"## Results\n### 1. Historical marine environmental geography\n"+hist,"### 2. Historical model agreement and complementary classifications\n"+obs,"### 3. Extent of coastal novelty under contrasting pathways\n"+extent,"### 4. Recorded breeding geography and monitoring strata\n"+recorded,"### 5. Aggregate timing and local uncertainty\n"+timing,"### 6. Historical ecological context and failed biological checks\n"+bio+"\n\n"+context+"\n\n"+failure,"## Discussion\n"+discussion,"## References\n"+refs,"## Data Accessibility Statement\n"+availability,"## Tables\n"+table,"## Figure legends\n"+"\n\n".join(newcaps)])
    si=require(si,"Beyond sea ice: winter polynyas and future marine climate exposure at Antarctic penguin breeding coasts",TITLE)
    si=si.replace("Run 46604370272, artifact 15465346698. ","").replace("Fig. S1","Fig. S3.1").replace("Fig. S2","Fig. S3.2").replace("**Figure S1.**","**Figure S3.1.**").replace("**Figure S2.**","**Figure S3.2.**")
    # Historical supplement is not an anonymous repository and contains no live author URL.
    si=si.replace("Figures 3–5 retain the same numerical inputs and add geographic graticules","Figures 2–4 retain the same numerical inputs and geographic graticules")
    si=si.replace("See Fig. 5 and the associated annual timing tables.","See Fig. 4 and the associated annual timing tables.")
    si=si.replace("## Appendix S5. Seasonal physical and optical proxy panels","The descriptive late-period monitoring table is derived solely from the existing 27-model primary flags and fixed source-record labels. All-coast partition: 374 both, 310 high-only, zero moderate-only, 678 neither-agreed; respective paired unclipped counts 42, 38, zero, 319. Recorded counts and label overlaps are in Table 1 of the main text. Geographic blocks overlap between groups. This is not a risk or protected-area priority score.\n\n## Appendix S5. Seasonal physical and optical proxy panels")
    cover="""# Diversity and Distributions — cover letter (author-review draft)

Dear Editors,

Please consider the Research Article “"""+TITLE+"""”. The following answers address the journal's five editorial questions.

## 1. Biogeographical dimension
We quantify the extent and timing of conditional marine climate novelty around fixed Antarctic coastal rock and the recorded breeding geography of three penguin taxon labels. A geographically explicit common reference, 27 climate models and nested member sensitivity distinguish continental exposure contrasts from model agreement at individual locations.

## 2. Conservation implications
The dedicated Conservation implications section uses both-pathway, high-only and neither-agreed exposure strata to motivate comparative monitoring. Late-century agreed exposure differs by 16.8 percentage points, but location-specific delays are not robust and all 21 high-only recorded tiles require sea-ice clipping in at least one field. We distinguish candidate survey strata from validated refugia, demographic risk or priority areas.

## 3. Novel insights
All 27 individual-model area differences are positive; the contrast persists under nested weighting of 49 members, whereas agreement on paired local delay largely disappears. Multiple environmental descriptors yield complementary classifications, without evidence for uniquely three-variable necessity. Historical polynya geography and a modest optical-proxy association provide separate context, not a demonstrated future ecological pathway.

## 4. Relevance beyond this system
Many central-place breeders occupy geographically fixed reproductive sites while the surrounding environment changes. Our fixed-landscape comparison separates environmental exposure, location-specific agreement and biological vulnerability, and makes support and denominator changes explicit. The monitoring implication is a transferable study design hypothesis, not a validated universal prioritisation rule.

## 5. Broad interest
Climate-smart conservation biogeography must avoid interpreting projected exposure as species susceptibility or future population loss. We complement recent penguin suitability and protected-area analyses by characterising exposure at existing breeding landscapes, including the limits of local inference. The complete ensemble and negative checks make the scope of environmental and ecological claims transparent.

[AUTHOR HOLD: insert confirmed corresponding-author details, exclusive-submission declaration, approved anonymous underlying-data link or specific prior Senior Editor exception, conflict and funding statements, and APC waiver request if applicable. No approval or waiver is assumed. Do not submit this draft.]"""
    write(review/"DDI_MAIN_TEXT_v11.md",main);write(review/"DDI_SUPPORTING_INFORMATION_v11.md",si)
    write(author/"DDI_COVER_LETTER_v11.md",cover)
    write(review/"TITLE_PAGE_ANONYMOUS.md","# "+TITLE+"\n\nRunning title: "+RUNNING+"\n\nResearch Article\n\nNo identifying author details.")
    write(author/"TITLE_PAGE_IDENTIFYING_DRAFT.md","# "+TITLE+"\n\nResearch Article\n\n[Full author names and order; one corresponding author; affiliations where work was done; current addresses if different; institutional emails; submitting author ORCID.]\n\n## Acknowledgements and funding\n[Confirm funders, grants, provider acknowledgements, permissions and contributors.]\n\n## Author contributions and conflicts\n[Confirm CRediT roles and all conflicts.]\n\n## Biosketch\n[Author-approved research interests: 30–100 words for one author; up to 150 for three, or team description for >3.]\n\n## Data accessibility\n[Approved anonymous repository route or specific Senior Editor exception; no current link or permission assumed.]\n\n## Approval\n[All authors confirm manuscript, sources, analytical code, AI disclosure, contributor roles, exclusive submission and publication rights.]")
    # Preserve final v04 geographic images; name by new figure number.
    for n,o in mapping.items():
        for ext in ["png","svg"]:
            p=list(v04.glob(f"Fig{o}_*.{ext}"));assert len(p)==1
            shutil.copy2(p[0],review/re.sub(r"^Fig[1-5]_","Fig"+str(n)+"_",p[0].name))
    for o,n in [("FigS1","FigS3.1"),("FigS2","FigS3.2")]:
        for ext in ["png","svg"]:
            p=list(v04.glob(o+f"_*.{ext}"));assert len(p)==1
            shutil.copy2(p[0],review/p[0].name.replace(o,n,1))
    for f in ["CMIP6_441_STORE_CROSSWALK.csv","CMIP6_COLLECTION_CITATIONS.csv","CMIP6_DATA_REFERENCES.md"]:
        shutil.copy2(v04/f,author/f)
    for f in ["citation_receipt.json","current_replay_receipt.json","legacy_replay_receipt.json","rights_metadata_receipt.json","TECHNICAL_GATE.md"]:
        shutil.copy2(v04/f,author/f)
    shutil.copy2(decision,author/"DDI_FIRST_DECISION.md")
    abstract_words=len(abstract.split());body_words=len(main.split("## Introduction",1)[1].split("## References",1)[0].split())
    assert abstract_words<=300 and body_words<=6000 and len(RUNNING)<40
    assert 6<=len(KEYWORDS.split(", "))<=10 and KEYWORDS.split(", ")==sorted(KEYWORDS.split(", "),key=str.lower)
    answers=re.split(r"^## [1-5]\. [^\n]+\n",cover,flags=re.M)[1:6]
    counts=[len(a.split()) for a in answers];assert len(counts)==5 and max(counts)<=100
    assert "### Conservation implications" in main
    assert [int(n) for n in re.findall(r"^\*\*Figure (\d)\.\*\*",main,re.M)]==[1,2,3,4,5]
    for token in ["16.781","15.083","49.432","27.24%","9.62%","0.37%","−0.833","399","56","21","31"]:
        assert token in main,token
    for forbidden in ["github.com/zuizui0223","zuizui0223","46604370272","15465346698"]:
        assert forbidden not in main and forbidden not in si,forbidden
    for p in review.glob("Fig*.png"):
        with Image.open(p) as im:im.verify()
        ET.parse(p.with_suffix(".svg"))
    assert len(list(review.glob("Fig*.png")))==7
    receipt=dict(status="DDI_V11_AUTHOR_REVIEW_QA_PASS",first_target="Diversity and Distributions",abstract_words=abstract_words,main_words=body_words,cover_answer_words=counts,models=27,members=49,collections=81,stores=441,recorded_monitoring_strata=[56,21,0,31],figures=7,unchanged_scientific_endpoints=True,new_biological_effect=False,anonymous_repository="HOLD",full_anonymous_replay="HOLD",rights="HOLD",author_approval="HOLD",submission=False,notes="Review-format Markdown, not submission-ready line-numbered Word; map scale bars rendered, visual readback pending. Author-only receipts are not for anonymous reviewer upload.")
    write(author/"QA.json",json.dumps(receipt,indent=2))
    print("DDI_V11_QA",json.dumps(receipt))
    print("MONITORING_STRATA",strata.to_json(orient="records"))
if __name__=="__main__":
    run(*map(Path,__import__("sys").argv[1:6]))
