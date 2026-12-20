"""GCB-08r4: scoped ecological integration following ecology.py (08r3)."""
import argparse, hashlib, json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

p=argparse.ArgumentParser()
p.add_argument('--result',type=Path,default=Path('../../research/signy_highres/highres_results.json'))
args=p.parse_args()
raw=args.result.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='5e05e069cc68aad506730366b1125827be52e72ad15e87d83b00112252b8ce4b'
r=json.loads(raw)
s=r['scores']
def rec(t,n,k):return next(x for x in s[t][str(n)] if x['status']==k)
assert r['resolution']['eligible_by_min_cells']=={'2':23,'5':19,'10':17}
assert r['resolution']['trips_adding_cells']==22
assert rec('local_q90',5,'onlyH')['conditional_trips']==2
assert rec('local_q90',5,'shared')['conditional_trips']==0
h=rec('local_half',5,'onlyH'); sh=rec('local_half',5,'shared')
assert h['conditional_trips']==19 and sh['conditional_trips']==15
def f(v,n=1):return f'{v:.{n}f}'
def ci(v,n=1):return ' (95% interval '+f(v[0],n)+' to '+f(v[1],n)+')'
def replace(p,txt):
    if not p.runs:p.add_run(txt);return
    p.runs[0].text=txt
    for run in p.runs[1:]:run.text=''
def header(d):
    for sec in d.sections:
        for p in sec.header.paragraphs:
            for run in p.runs:
                if '08r3' in run.text:run.text=run.text.replace('08r3','08r4')
def before(p,txt,style='Normal'):
    return p.insert_paragraph_before(txt,style)
def ref(p,txt):
    x=before(p,txt,p.style);x.paragraph_format.left_indent=p.paragraph_format.left_indent
    x.paragraph_format.first_line_indent=p.paragraph_format.first_line_indent
    x.paragraph_format.space_after=p.paragraph_format.space_after
    return x

d=Document('mina_GCB_manuscript.docx')
a=d.paragraphs
assert len(a)==154 and a[74].text=='Discussion' and a[89].text=='Data and code availability'
assert a[40].text=='Excursions from the colony' and a[71].text=='Surface temperature and salinity matched in different places'
header(d)
changes={
3:("Breeding penguins must return to a colony to provision offspring. As the ocean warms, can deeper dives preserve access to familiar water without longer journeys? We combined end-of-century projections around the Antarctic Peninsula and South Orkney Islands with diving and feeding observations. Near Palmer, almost every previously matched temperature–salinity combination recovered at a different depth was found deeper, about 21 m below the original layer on average under high emissions. Across 90 breeding tiles, observed Adélie dive limits left 35.7% of historical conditions unmatched under high emissions and 13.5% under moderate emissions; even searching to 100 m under high emissions left 17.7% unmatched. Extending depth by 25% recovered 36.4% of conditions lost only under high emissions, versus 8.2% for radius. In a separate high-resolution Signy comparison of 23 chinstrap excursions, estimates from recorded movements gave 2.9 additional minutes for ten deeper dives versus 154 minutes for a longer round trip. Most spatially supported excursions already retained familiar conditions under the primary matching tolerance; with a narrower tolerance, deeper diving recovered more conditions per added hour. These patterns suggest that the potential value of vertical behavioural flexibility depends on the breadth of conditions usable by predators and prey, and that flexibility cannot erase the difference between emissions scenarios."),
6:("For a penguin provisioning a chick, a change in the ocean can alter two journeys: the trip from the nest to a feeding patch and the descent from the surface to prey. Central-place foraging theory predicts that a more distant patch must compensate for additional return travel (Orians & Pearson, 1979). Optimal-diving theory treats descent, ascent, underwater feeding and surface recovery as competing demands on time and oxygen (Kramer, 1988; Houston & Carbone, 1992). Climate change can displace water vertically without moving it far from the colony. This raises a question at the intersection of the two theories: when can a parent retain access to former conditions by changing the dive rather than the journey?"),
10:("We expect vertical flexibility to be most useful where familiar conditions disappear from routine diving depths but persist nearby in deeper water. Where a broad range of conditions remains usable, neither additional depth nor distance may be needed; where familiar conditions disappear throughout the local water column, both strategies may fail. The ecological breadth of usable conditions should therefore mediate the value of behavioural compensation. Our physical matching tolerances provide alternative definitions of that breadth, not measured tolerances of penguins or their prey."),
11:("We compared gains from extending dive depth and foraging radius, distinguishing conditions lost only under high emissions from those lost in both scenarios. We then asked how often penguins reach the relevant depths and whether they feed there, and compared environmental recovery per additional time using the same tracked chinstrap excursions and finer ocean fields. Finally, we asked how much of the exposure difference between emissions scenarios persists when searching to 100 m."),
14:a[14].text+" The local time-budget comparison was an exploratory extension; its geometry, coverage thresholds and matching-tolerance sensitivities were fixed before scoring future recovery.",
48:a[48].text+" The local high-resolution time-budget analysis is detailed in Biology Supplement section 15.",
76:("The value of vertical proximity depended on what was lost. For conditions missing only under high emissions, a proportional extension of Adélie dive depth brought more than four times as many back within reach as the same increase in radius. For those missing in both scenarios, neither modest extension recovered much in the regional ensemble. Equal proportional extensions need not cost equal time. The separate Signy analysis connects these physical opportunities with the time constraints of a returning parent rather than combining regional Adélie gains with chinstrap movement costs."),
78:("The apparent influence of radius weakened when we matched the number of model columns in the regional ensemble. At Signy, the native high-resolution model gave distinct spatial opportunities to 22 of 23 excursions when radius increased. The new comparison therefore allows a longer journey to find different water rather than merely traversing a single coarse grid cell. Its single-member climate trajectory nevertheless complements rather than replaces the regional ensemble."),
80:("Central-place and optimal-diving theory suggest a nested time budget: a parent pays for commuting once per trip and for depth on each dive. In the Signy comparison, the extra time for ten deeper dives was small relative to a longer round trip, although the depth cost accumulated with repeated dives. Under narrower matching, deeper diving yielded a larger time-normalised recovery even when horizontal expansion opened new water columns. Under broader matching, most trips had little to recover in the first place. This suggests a conditional response: a parent exploiting prey associated with a narrow range of water properties could first adjust depth if profitable patches persist below its routine dives; a parent exploiting a broader range might not need to adjust at all."),
87:("This time-budget perspective generates testable predictions. If prey track the displaced water and capture rewards compensate for the longer underwater commute, parents should maintain familiar horizontal patches while adjusting dive depths and the time devoted to feeding at depth. Marginal-value reasoning predicts adjustments of residence time as travel time changes (Charnov, 1976), but surface recovery and oxygen constraints can reverse a simple increase in underwater feeding time (Houston & Carbone, 1992). If prey do not track water properties, or if their profitable depths exceed diving capacity, longer trips or lower provisioning rates may instead follow."),
95:a[95].text+" We acknowledge the iHESP collaboration (QNLM, TAMU and NSF NCAR), the MESACLIP and iPOGS modelling teams, NSF AGS grant 2231237 and National Academies of Science Gulf Research Program grant 2000013283 supporting those simulations, and the TACC Frontera and NSF NCAR computing resources.",
88:("The key ecological prediction is thus not universally deeper diving. It is a shift in the balance between local vertical searches and longer journeys as prey distributions, usable environmental breadth and diving capacity change. Simultaneous prey profiles, tracking and chick provisioning could reveal which of these alternatives parents adopt. Our estimated analogue recovery per additional hour is a measure of environmental opportunity, not prey intake, energetic return or an observed optimal strategy.")
}
for i,t in changes.items():replace(a[i],t)
assert len(a[3].text.split())<=230, len(a[3].text.split())
before(a[43],"Time budgets and native-grid recovery at Signy",'Heading 2')
before(a[43],("For an exploratory comparison of 23 chinstrap return excursions (19 deployments, three seasons), we used the maximum displacement and the tenth-deepest complete dive-cycle peak as each excursion's radius and depth limits. We estimated the additional full-cycle time for ten dives at 25% greater depth from within-deployment depth–duration relationships, including the following surface interval, and added round-trip travel time for 25% greater radius from observed outbound and inbound radial velocities. Only observed depth-curve support and positive paired time costs qualified."))
before(a[43],("We evaluated both expansions for the same excursions at Gourlay Point using native 0.1° CESM-HR ocean simulations (member 003; Castruccio et al., 2024a, 2024b, 2025; Chang et al., 2026), retaining at least five common wet baseline columns and matching 1986–2005 to 2081–2100 under RCP4.5 and RCP8.5. We held historical reference mass and initial loss class fixed. Recovery per extra hour was calculated separately for each expansion and summarised by deployment medians, with season-stratified bootstrap intervals. The primary tolerance was the local historical 90th percentile of absolute monthly anomalies; alternative tolerances and supports were specified before scoring (Biology Supplement, section 15)."))
before(a[71],"Time and environmental opportunity on the same excursions",'Heading 2')
before(a[71],("Across the 23 chinstrap excursions, estimated median additional time was 2.9 min for ten deeper dive cycles and 154 min for the extended round trip. The native grid provided 12 wet columns within 10 km and 41 within 20 km; 19 excursions met the five-column criterion, and extending radius added distinct columns in 22 of all 23 excursions. Under the primary local tolerance, 17 of the 19 supported excursions had no missing high-emissions conditions; the two remaining excursions recovered all their high-only losses by depth and none by radius, with too few loss-bearing deployments for an interval."))
before(a[71],(f"With half the primary tolerance, all 19 supported excursions had high-only losses. Median fractions of these recovered by depth and radius were {f(h['D_pct_median'])}% and {f(h['R_pct_median'])}%, respectively. The paired advantage of depth, expressed as recovery of all historical reference conditions per extra hour, was {f(h['difference_all_median'])} percentage points per hour{ci(h['difference_all_ci95'])}; results conditional on missing conditions also favoured depth, including when each season was omitted. The broadest tolerance left no losses among supported excursions. This sensitivity is distinct from the primary tolerance and from the 13-model regional ensemble (Table B8)."))
before(a[93],"The native-grid comparison uses GDEX datasets d651007, d651043 and d651009 (Castruccio et al., 2024a, 2024b, 2025). The extraction, time-budget code and aggregate calculations are archived in research/signy_highres and research/signy_time_cost; independent GitHub Actions runs 50605501898 and 50606121918 yielded identical aggregate results.")
# alphabetical author-date bibliography, identical to existing formatting
common="Castruccio, F. S., Chang, P., Danabasoglu, G., Fu, D., Rosenbloom, N. A., Zhang, Q., King, T., & Liu, X."
for txt in [
common+" (2024a). MESACLIP: A 10-member ensemble of CESM HR historical (1920–2005) simulations [Data set]. NSF National Center for Atmospheric Research. https://doi.org/10.5065/7N1X-K278",
common+" (2024b). MESACLIP: A 10-member ensemble of CESM HR RCP 8.5 (2006–2100) simulations [Data set]. NSF National Center for Atmospheric Research. https://doi.org/10.5065/PNCR-5S34",
common+" (2025). iPOGS: CESM HR simulations under the RCP 2.6 and RCP 4.5 (2006–2100) scenario [Data set]. NSF National Center for Atmospheric Research. https://doi.org/10.5065/PNFP-T325",
"Chang, P., Fu, D., Liu, X., Castruccio, F. S., Prein, A. F., Danabasoglu, G., Wang, X., Bacmeister, J., Zhang, Q., Rosenbloom, N., King, T., & Bates, S. C. (2026). Future extreme precipitation amplified by intensified mesoscale moisture convergence. Nature Geoscience, 19, 33–41. https://doi.org/10.1038/s41561-025-01859-1",
"Charnov, E. L. (1976). Optimal foraging, the marginal value theorem. Theoretical Population Biology, 9, 129–136. https://doi.org/10.1016/0040-5809(76)90040-X"]:
    ref(a[102],txt)
ref(a[109],"Houston, A. I., & Carbone, C. (1992). The optimal allocation of time during the diving cycle. Behavioral Ecology, 3, 255–265. https://doi.org/10.1093/beheco/3.3.255")
ref(a[110],"Kramer, D. L. (1988). The behavioral ecology of air breathing by aquatic animals. Canadian Journal of Zoology, 66, 89–94. https://doi.org/10.1139/z88-012")
ref(a[116],"Orians, G. H., & Pearson, N. E. (1979). On the theory of central place foraging. In D. J. Horn, G. R. Stairs, & R. D. Mitchell (Eds.), Analysis of ecological systems (pp. 155–177). Ohio State University Press.")
d.save('mina_GCB_manuscript.docx')

b=Document('mina_GCB_biology.docx')
assert len(b.paragraphs)==152 and len(b.tables)==9
header(b)
def body(t):
    q=b.add_paragraph(t,'Normal')
    for run in q.runs:run.font.size=Pt(10.5)
    return q
def head(t,level=2):return b.add_heading(t,level)
def tab(title,headers,rows,widths):
    cap=head(title);cap.paragraph_format.keep_with_next=True
    t=b.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
    for c,w in zip(t.columns,widths):c.width=Inches(w)
    for i,values in enumerate([headers]+rows):
        cells=t.rows[0].cells if i==0 else t.add_row().cells
        tr=t.rows[i]._tr.get_or_add_trPr()
        if i==0:tr.append(OxmlElement('w:tblHeader'))
        tr.append(OxmlElement('w:cantSplit'))
        for j,(c,x) in enumerate(zip(cells,values)):
            c.width=Inches(widths[j]);c.text=str(x)
            for q in c.paragraphs:
                q.paragraph_format.space_after=Pt(3);q.paragraph_format.space_before=Pt(2)
                for run in q.runs:run.font.size=Pt(9);run.bold=(i==0)
    return t
def pv(v):return '—' if v is None else f(v)
def pair(x,fields):return ' / '.join(pv(x.get(k)) for k in fields)
def dif(x,k='difference'):
    if k+'_median' not in x:return '—'
    m=f(x[k+'_median']);v=x.get(k+'_ci95')
    return m+(' ['+f(v[0])+', '+f(v[1])+']' if v else ' (descriptive)')

head("15   Central-place time budgets and local vertical compensation",1)
head("Alternative searches within the same excursion")
body("Central-place foraging and optimal-diving theory distinguish the round-trip commute to a patch from the repeated vertical commute between surface and prey (Orians & Pearson, 1979; Kramer, 1988; Houston & Carbone, 1992). This exploratory extension compares recovered environmental opportunity per unit of additional time on the same return excursions rather than treating proportional increases in depth and radius as equal effort. We retained the original 161 paired deployments and verified all 325 archived source hashes; the comparison used chinstrap GPS and pressure records from Signy (Trathan et al., 2025a, 2025b).")
body("Complete cycles were bounded by shallow intervals of at least 10 s at ≤2 dbar, with a qualifying excursion above 5 dbar lasting at least 10 s and no pressure gap >10 s. Corrected pressure was converted to metres. Cycle duration included the following surface interval when continuous and ≤300 s. We associated each peak with a speed-screened GPS fix within 300 s, >2 to ≤100 km from the first fix. Within each deployment we fitted median full-cycle duration against observed median depth in 10-m bins containing at least ten cycles, linearly interpolating only between supported bins. The increase from the tenth-deepest complete cycle's peak (H) to 1.25H was multiplied by ten, the repeated-access benchmark (not a number of capture events).")
body("Return excursions used the 1-km colony return rule, ≥1 h duration, ≥5 km extent, ≥90% pressure-minute coverage with bounds within five minutes and the GPS continuity criteria of section 7. Radius R was measured from the initial fix. We required R and H ≤80 km and 80 m respectively, valid depth-curve support at both endpoints, and ≥3 valid radial-velocity segments on each leg with gaps ≤10 min. We divided the trip at its furthest displacement and estimated median positive radial movement speeds on outgoing and incoming legs. The extra round-trip time was 0.25R/v_out + 0.25R/v_in, with consistent units. Only finite positive costs entered efficiency comparisons. GPS and dive shifts applied equally did not change intervals; differential logger offset remains unknown.")
body("The paired cost sample comprised 23 chinstrap excursions from 19 deployments and three austral seasons. One Adélie excursion and no gentoo excursion qualified; no species comparison is inferred. Deployment-weighted median starting R was 14.31 km and H was 57.63 m. The median full-cycle additional time for ten deeper dives was 2.87 min (95% interval 2.12–3.86), versus 153.63 min (136.13–172.27) for the longer round trip. Using path speeds gave 126.58 min (107.47–136.93) for the radius extension; changing all qualifying cycles would add 32.48 min (20.84–54.16) at the median. The time contrast is inferred from observed movements, not an actual imposed extension or energy expenditure. It depends on the number of modified dives and assumes the estimated timing relationship persists.")
head("Matching the local ocean at native resolution")
body("We used monthly potential temperature and salinity from CESM1.3-HR POP2, native curvilinear nominal 0.1° ocean grid (3600 × 2400, 62 vertical levels), matching member 003 of MESACLIP historical, iPOGS RCP4.5 and MESACLIP RCP8.5 (Castruccio et al., 2024a, 2024b, 2025; Chang et al., 2026). We compared December, January and February climatologies in 1986–2005 versus 2081–2100. Earlier historical years avoid mixing the RCP experiments into the baseline. The RCPs are distinct from the SSPs used in the regional ensemble, and this independent sensitivity uses one model member. Eighteen source files provided exactly 60 months for each variable and scenario. We used native grid cells without horizontal or vertical remapping.")
body("The historical reference frame consisted of common wet native columns from 2 to 100 km of Gourlay Point (60.7309°S, 45.5863°W) at the model's nearest-to-30-m layer (25 m), area-weighted and equally weighted across three calendar months. Candidate depths were wet native centres 5, 15, …, 95 m, with no extrapolation. We compared (R,H), (1.25R,H) and (R,1.25H) on the same historical references. The primary support threshold was at least five common wet columns within R, with thresholds of two and ten as sensitivities. There were 1,047 reference columns, 12 within 10 km and 41 within 20 km; median wet cell area was 29.52 km². Baseline counts across the 23 excursions ranged from 4 to 421 (median 21) and expanded counts from 4 to 656 (median 31). Twenty-two excursions gained distinct columns. Support at thresholds of two, five and ten was 23, 19 and 17 excursions, respectively. The same coarse local comparison had only two excursions satisfying its original five-raw-column and two-native-column common support rule; the revised count does not imply identical grid masks or thresholds.")
body("The primary T–S matching tolerance for each variable was the 90th percentile of absolute deviations of historical monthly values from their own calendar-month climatology at reference columns, pooled across years, months and cells: 1.228 °C and 0.385 g/kg. Pre-specified sensitivities used half and 1.5 times this tolerance and the original coarser CESM2 tolerances. These are physical definitions of analogue similarity, not estimates of the niche or physiological tolerance of prey. A historical reference needed a simultaneous T and S match at a candidate depth and location in the same calendar month. We determined high-only and shared losses under the baseline geometry and kept their denominators fixed when either search dimension expanded. We scored recovery under RCP8.5.")
head("Efficiency and uncertainty")
body("For each trip and loss class, let M be the mass of historical references missing within initial R and H, and let G_D and G_R be the masses recovered by the two alternative expansions, each expressed relative to the same total historical reference mass. Let t_D and t_R be their respective estimated extra hours. Conditional efficiency is 100G_i/(M t_i) for M>0; unconditional efficiency is 100G_i/t_i, including zero gain when M=0. The paired contrast is depth minus radius efficiency. When M=0, conditional efficiency is undefined; no zero conditional value or pseudocount was inserted. Conditional rates may exceed 100 percentage points per hour because they divide a bounded recovery fraction by a short incremental time, not because more than 100% of conditions can be recovered. The rates are not linear predictions of recovery over a full extra hour.")
body("We first took medians across excursions within deployment and then across deployments. We calculated paired differences before aggregation and used a within-season deployment bootstrap (9,999 replicates, seed 20261220) for percentile intervals when at least six deployments and two seasons supported the estimand. We repeated the comparison omitting each season. The 13-model regional ensemble cannot resolve many of these radii and its pooled Adélie recovery fractions were not divided by chinstrap trip costs. The local analysis uses the same trip geometry and timing for both modelled gains; we retain primary and sensitivity results without selecting a favourable matching rule.")
head("Results")
body("Under the primary historical q90 tolerance, 17 of 19 excursions with at least five native columns had no high-emissions loss mass; none had shared loss mass. The remaining two, from different seasons, regained all high-only loss mass by greater depth and none by greater radius. No conditional interval was calculated because only two deployments contributed. The unconditional median contrast was zero. The broadest tolerance gave no loss-bearing excursions at this support threshold.")
rows=[]
for key,label in [('local_q90','Primary q90'),('local_half','Half q90'),('original_CESM2','Original CESM2'),('local_1p5','1.5 × q90')]:
    for k,lab in [('onlyH','High only'),('shared','Both')]:
        x=rec(key,5,k)
        rows.append([label,lab,f"{x['conditional_trips']}/{x['supported_trips']}",pair(x,['D_pct_median','R_pct_median']),pair(x,['D_eff_median','R_eff_median']),dif(x)])
tab("Table B8. Local recovery and conditional efficiency at the five-column support threshold",
    ['Tolerance','Loss class','Trips with loss / eligible','Recovery D / R (%)','Conditional D / R (pp/h)','Paired Δ (pp/h), 95% interval'],rows,[1.05,.75,.83,1.0,1.25,1.67])
body("D = depth increase; R = radius increase; pp/h = percentage points of the missing group recovered per additional hour. Values are medians after pooling by deployment; paired Δ is computed before aggregation. A dash denotes undefined conditional efficiency; descriptive values have no interval when support is insufficient. The primary q90 and three alternative tolerances are all reported as specified before scoring.")
body(f"With half the primary tolerance, high-only loss mass occurred in all 19 eligible excursions (16 deployments, three seasons). The paired conditional difference was {dif(h)} pp/h; the paired unconditional difference was {dif(h,'difference_all')} pp/h. Fourteen deployments favoured depth, one tied and one favoured radius. Shared losses occurred in 15 excursions (12 deployments); all twelve loss-bearing deployments favoured depth, with conditional and unconditional contrasts of {dif(sh)} and {dif(sh,'difference_all')} pp/h. The high-only conditional and unconditional intervals remained positive after deleting each season. The shared unconditional interval included zero after excluding the largest season (2018).")
rows=[]
for n in [2,5,10]:
    for k,l in [('onlyH','High only'),('shared','Both')]:
        x=rec('local_half',n,k);rows.append([f'≥{n} columns',l,f"{x['conditional_trips']}/{x['supported_trips']}",dif(x),dif(x,'difference_all')])
for season,rr in sorted(s['local_half']['leave_season'].items()):
    for x in rr:
        rows.append([f'Omit {season}', 'High only' if x['status']=='onlyH' else 'Both', f"{x['conditional_trips']}/{x['supported_trips']}",dif(x),dif(x,'difference_all')])
tab("Table B9. Pre-specified narrow-tolerance sensitivity: support and season omission",
    ['Subset','Loss class','Trips with loss / eligible','Paired conditional Δ (pp/h), 95% interval','Paired unconditional Δ (pp/h), 95% interval'],rows,[1.02,.75,.90,1.94,1.94])
body("Season omissions use the five-column support threshold. Unconditional rates use all historical references, not only missing conditions. Support and loss counts are excursion counts; estimation and confidence intervals use deployment-level summaries. Full results for all four matching tolerances and support thresholds, including the alternate path-speed contrast, are archived with the code.")
head("Relevance to foraging theory")
body("The local analysis resolves an ecological possibility: extra horizontal search now accesses distinct water columns, but if profitable prey remain associated with a narrow set of water conditions, a repeated deeper search can offer greater opportunity per additional time. At broader matching tolerances the same animals already have access to analogous water, so additional movement may be unnecessary. Optimal foraging requires information about prey encounter, capture, energetic gains, oxygen use and provisioning; neither analogue matching nor time alone specifies the payoff function. A test would pair prey profiles and realised prey capture with trip duration, repeated dive cycles and returns to the nest. The single CESM-HR member, alternative historical period and RCP forcings prevent treating these local sensitivities as a replication of the SSP ensemble's numerical loss rates.")
body("Code and source inventories: research/signy_time_cost, research/signy_paired_efficiency and research/signy_highres in zuizui0223/mina. GitHub Actions runs 50605501898 (native extraction and direct BAS replay) and 50606121918 (independent verified deidentified trip-cost replay) produced identical aggregate JSON; the eight main tolerance/class rows and all support and season-omission comparisons derive from the archived highres_results.json. Original paths and tags are not redistributed. Dataset DOIs and model paper are given in the main text references.")
b.save('mina_GCB_biology.docx')
print("GCB-08r4 integrated; abstract words",len(a[3].text.split()),"supplement tables",len(b.tables))
