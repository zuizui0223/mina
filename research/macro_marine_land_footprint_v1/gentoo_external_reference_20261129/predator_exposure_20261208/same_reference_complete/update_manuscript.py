"""Integrate the completed same-reference bridge without changing the main claim."""
from pathlib import Path
import argparse,hashlib,json,re

P=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path,default=P/'baseline/MANUSCRIPT_V0_16_CORE.md')
source=parser.parse_args().source
original=source.read_text(); text=original

old=next(p for p in text.split('\n\n') if p.startswith('**Working manuscript'))
text=text.replace(old,'**Working manuscript v0.17 — 14 December 2026. Core-source author-review candidate.** Title, abstract, five main figures and four preceding supplements retained from v0.16. Completed all four tolerance settings for the same-reference bridge and added exact matching-cell T/S accounting (Figure S5, Table S11).',1)

old=next(p for p in text.split('\n\n') if p.startswith('We use the spatial context'))
new='''We use seabird breeding locations to define finite search domains. Breeding-stage-dependent horizontal and vertical niche partitioning is established at Signy (Clewlow et al., 2019), but our search caps are not measured movement limits and familiar climate is not necessarily preferred habitat. Independent tracking records identify historical marine-use positions for evaluating the same physical comparison. We ask whether higher emissions reduce joint availability beyond individual component loss, whether the distinction persists under variability-based calibration, and whether it occurs at seabird-use locations; contrary geographic and behavior-specific results are retained. Depth-resolved thermal exposure and vertical climate velocity are established (Brito-Morales et al., 2020; Santana-Falcón & Séférian, 2022; Gruenburg et al., 2025); Rizzi et al. (2026) also implement three-dimensional temperature analogue velocity in the Mediterranean. Our contribution is joint temperature–salinity co-occurrence and deeper-versus-shallower recovery under equal adjacent-layer opportunity near breeding sites. Regional near-30-m historical references differ from circumpolar surface queries. A separate same-reference regional analysis connects fixed-layer separation and deeper recovery for identical shallowest-layer or near-30-m references. Comparing one adjacent level above and below near 30 m controls the simplest increase in search opportunity. The circumpolar surface, regional bridge, directional depth and observed-use comparisons have distinct supports and share climate models; they are not independent validations.'''
text=text.replace(old,new,1)
preserved_intro=old

start=text.index('### Same-reference separation and recovery')
end=text.index('### Observed Signy depth envelopes',start)
old=text[start:end]
new='''### Same-reference separation and recovery

The post-result reviewer bridge retains the regional 13-model, 38-tile common near-30-m wet roster for both shallowest (0.506–6 m) and near-30-m (25–32.21 m) historical references, with 100/1,000-km future searches. We extend SD1 to all four fixed T/S tolerances (annual 0.5/1/2 SD and absolute T=0.25°C/S=0.1), preserving queries, candidates and weighting (Tables S8/S11; Figs S3/S5). Fixed-layer failures are partitioned into individual-match absence or both individual matches present without a joint match (split). The identical query is then classified by deeper-only, shallower-only, bidirectional recovery or residual loss to 100 m. The paired subset P retains individual matches in both scenarios. P-denominator contrasts share that cohort; recovery conditional on P and split has a scenario-dependent denominator. Cohorts also differ across tolerances and radii.

For each split/deeper-only query, we select the shallowest matching native level, then minimum standardized Chebyshev distance within that level, resolving ties by native index. At the same future horizontal cell, reference-layer residual plus deeper-minus-reference T/S difference equals deeper-layer residual. Conditional means and sign fractions are ratios of aggregated query-weighted numerators and split-deeper-only mass; model-equal, institution-equal and MRI-omission summaries retain zero-denominator outcomes as undefined. At the shallowest layer, recovery is necessarily deeper. This selected-match description does not independently test direction or mechanism.

'''
text=text[:start]+new+text[end:]
preserved_methods=old

boundary='### Directional recovery and empirical depth-envelope contrasts recur at Signy (Fig. 5)'
newresult='''Extending the bridge across all four tolerances retained high-emissions shallow split-to-deeper mass at both radii (Fig. S5; Table S11): 1.38–1.78% of all references at 100 km and 2.00–44.46% at 1,000 km, surviving MRI omission. Wide-radius recovery occurred in all 13 models at half SD and absolute tolerance, seven at SD1, and two at 2 SD; CMCC supplied 85.43% at 2 SD. Every selected high-emissions deeper match was saltier than the same cell's reference layer. At SD1, cooler/saltier differences accounted for 93.57% of selected mass at 100 km and 75.92% at 1,000 km; the remainder was warmer/saltier. Conditional first-match depths averaged 28.48 and 19.40 m, respectively. The wide-radius mean temperature difference was positive at 2 SD (+0.291°C) and after MRI omission at SD1 (+0.033°C). Therefore the shared result is restored joint T/S matching, not universally cooler water. These conditional vertical differences concern the same future cell, not temporal changes.

'''
text=text.replace(boundary,newresult+boundary,1)

old=next(p for p in text.split('\n\n') if p.startswith('The principal directional evidence'))
new='''The principal directional evidence comes from the equal-opportunity adjacent-layer comparison: under high emissions, eight of thirteen models favor deeper recovery at both Biscoe and Signy, and five tie. These anchors and the regional comparison share models. Asymmetry also occurs under moderate emissions and does not consistently intensify under higher emissions. The separate same-reference bridge survives all four tolerances and MRI omission, while its magnitude and model support vary greatly. At SD1, seven models have nonzero wide-radius split mass and MRI contributes about half of its recovery. Within 100 km, scalar absence dominates and full-column recovery is incomplete. At the shallowest layer, only deeper recovery is geometrically possible. These diagnostics retain distinct reference sets and do not track a surface water mass sinking.'''
text=text.replace(old,new,1)
old=next(p for p in text.split('\n\n') if p.startswith('The vertical-offset and hydrographic diagnostics'))
new=old+' The completed shallow-reference bridge additionally identifies joint matches in warmer/saltier deeper water; the near-30-m adjacent-layer description cannot replace this distinct matching-cell account.'
text=text.replace(old,new,1)

legend='''**Supplementary Figure S5.** Full-tolerance same-reference bridge and exact matching-cell accounting (13 models, 38 regional tiles; historical shallowest-layer references; 2081–2100). (a,b) Under high emissions, split mass partitioned into deeper joint recovery (dark) and no recovery to 100 m (light), as percentages of all historical references, at 100 and 1,000 km. Labels give recovered mass; diamonds show moderate-emissions recovered mass. Tolerances are annual 0.5/1/2 SD or absolute T=0.25°C/S=0.1. All settings and weighting sensitivities are in Table S11. (c,d) Primary SD1 high-emissions means of the selected future cell's reference-layer residual relative to the historical query, its deeper-minus-reference difference, and its final deeper-layer residual, for temperature and salinity. The first two terms sum to the third. Means divide aggregated weighted numerators by recovered split mass; tolerances vary by model, so plotted residuals need not be zero. The selected level is the shallowest archived deeper match, followed by minimum standardized Chebyshev distance and native-index tie breaking. These are conditional spatial differences, not temporal changes, causal mechanisms or biological accessibility. At the shallowest layer, deeper recovery is the only possible direction. Warmer/saltier witnesses and limited model support remain in the complete tables.'''
text=text.replace('**Supplementary tables.**',legend+'\n\n**Supplementary tables.**',1)
text=text.replace('The five main and preceding three supplementary figures use retained original plotted values; Figure S4 adds the new diagnostic.',
    'Table S11: the completed four-tolerance bridge, exact matching-cell T/S records and all fixed weighting summaries (same_reference_complete/). The five main and preceding four supplementary figures retain their plotted values; Figure S5 adds the completed bridge.')
text=text.replace('The complete original sensitivity grids and permanent raw-source replay are not claimed.',
    'The full four-tolerance bridge is replayed; complete original sensitivity grids for other analyses and permanent raw-source replay are not claimed.')
text=text.replace('The core review bundle provides nine figure pairs, selected derived tables and rendering code;',
    'The core review bundle provides ten figure pairs, selected derived tables and rendering code;')

def abstract(t):return t.split('## Abstract\n',1)[1].split('\n\nKeywords:',1)[0]
def mainbody(t):return t.split('## Introduction\n',1)[1].split('## Figure legends',1)[0]
def results(t):return t.split('## Results\n',1)[1].split('## Discussion\n',1)[0]
def legends(t):
    return {m.group(1):m.group(0) for m in re.finditer(r'\*\*((?:Supplementary )?Figure [1-5S]+[1-5]?\.)\*\*[^\n]+',t)}

assert abstract(text)==abstract(original)
assert text.splitlines()[0]==original.splitlines()[0]
assert results(text).replace(newresult,'')==results(original)
oldleg=legends(original); newleg=legends(text)
assert len(oldleg)==9 and len(newleg)==10,(len(oldleg),len(newleg))
assert all(newleg[k]==v for k,v in oldleg.items())
body=mainbody(text)
qa={'original_sha256':hashlib.sha256(original.encode()).hexdigest(),
    'title_unchanged':True,'abstract_unchanged':True,'all_prior_result_text_unchanged':True,
    'nine_prior_figure_legends_unchanged':True,'abstract_words':len(abstract(text).split()),
    'main_words_including_headings':len(body.split()),
    'main_words_excluding_headings':len('\n'.join(l for l in body.splitlines() if not l.startswith('#')).split()),
    'new_figure':'S5','new_table':'S11','main_edit':'Bridge methods extended; one Results paragraph and two Discussion qualifications; Introduction condensed with full wording preserved.',
    'manuscript_sha256':hashlib.sha256(text.encode()).hexdigest()}
assert qa['main_words_including_headings']<=8000,qa
(P/'MANUSCRIPT_V0_17_CORE.md').write_text(text)
(P/'MANUSCRIPT_QA.json').write_text(json.dumps(qa,indent=2)+'\n')
(P/'EDITORIAL_PRESERVATION.md').write_text('# v0.17 editorial preservation\n\nThe following v0.16 passages were condensed/replaced in the current main text. All original Results and nine preceding figure legends remain verbatim in v0.17.\n\n## Original Introduction paragraph\n\n'+preserved_intro+'\n\n## Original bridge Methods\n\n'+preserved_methods)
print(json.dumps(qa,indent=2))
