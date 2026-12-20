"""Scoped r5 edits to the verified 08r4 artifact, using the Actions coarsening result."""
from pathlib import Path
import hashlib,json
from docx import Document
from docx.shared import Inches,Pt
from docx.oxml import OxmlElement
rfile=Path('coarsen_results.json')
assert hashlib.sha256(rfile.read_bytes()).hexdigest()=='e7e5e73eec555a4b033cce0275090e4694cab96478e8ef81ca693d161609e786'
r=json.loads(rfile.read_text());s=r['support'];assert all(r['native_check'].values())
assert s['native']['n5']==19 and s['1_0']['n5']==s['1_1']['n5']==0
def get(g,t='local_half',k='2',status='allH'):return r['scores'][g][t][status][k]
def fmt(v,n=1):return '—' if v is None else f'{v:.{n}f}'
def interval(x):
 if x['median'] is None:return '—'
 return fmt(x['median'])+(' ['+', '.join(fmt(i) for i in x['ci95'])+']' if x['ci95'] else ' (desc.)')
def change(p,t):
 assert p.runs
 p.runs[0].text=t
 for x in p.runs[1:]:x.text=''
def head(d):
 for sec in d.sections:
  for p in sec.header.paragraphs:
   for run in p.runs:run.text=run.text.replace('08r4','08r5')
def add(p,text,style='Normal'):
 return p.insert_paragraph_before(text,style)
d=Document('mina_GCB_manuscript.docx');a=d.paragraphs
assert len(a)==169 and a[80].text=='Discussion'
head(d)
change(a[0],'Vertical foraging flexibility can partly buffer climate exposure in breeding penguins')
change(a[3],"""Breeding penguins must return to a colony to provision offspring, but they can search for prey farther away or deeper in the water column. We asked whether vertical flexibility could preserve access to familiar temperature–salinity conditions under climate change. End-of-century projections near the Antarctic Peninsula showed that almost all conditions recovered at another depth reappeared deeper, on average about 21 m below their former layer. Across the regional model ensemble, increasing observed Adélie dive limits by 25% recovered more conditions lost only under high emissions than the same proportional increase in radius (36.4% versus 8.2%). For tracked chinstrap excursions, estimated additional time for ten deeper dives was 2.9 min, compared with 154 min for a longer round trip. Local ocean fields showed that both the availability of familiar conditions and the representation of horizontal search depend on matching tolerance and spatial grain. Nevertheless, even a 100-m search under high emissions left more regional historical conditions unmatched than present-day dive limits under moderate emissions (17.7% versus 13.5%). The unequal time costs of horizontal and vertical movement offer a link between central-place foraging and climate exposure: changing dive depth could partly buffer environmental displacement without moving the breeding site.""")
assert len(a[3].text.split())<=230
change(a[7],a[7].text+" Unlike a redistribution of the breeding range, a deeper search can take place within the same foraging ground; its potential value depends on how the two movement directions compete for the parent's time.")
change(a[11],a[11].text+" We also held the local ocean model fixed while coarsening its horizontal fields to test whether spatial grain changes apparent exposure and recovery within observed foraging distances.")
change(a[14],a[14].text+" The same-field coarsening experiment was an additional exploratory sensitivity specified before that comparison was scored.")
add(a[46],"Spatial grain within a single ocean model",'Heading 2')
add(a[46],"We aggregated the same CESM-HR fields into 0.25°, 0.5° and 1° latitude–longitude bins using common wet-area weights at each depth. We kept the native historical reference distribution, local matching tolerances, seasons, experiments, trip limits and estimated costs unchanged. We assigned coarse columns to wet-area centroids and shifted both bin origins by half a bin as a sensitivity. We retained the original five-column support criterion and also examined one- and two-column support. Within each support intersection we compared the same trips at native and coarse grain (Biology Supplement, section 16).")
change(a[75],a[75].text.replace("versus 154 min","(32 min if all qualifying cycles were modified), versus 154 min"))
change(a[76],"With half the primary tolerance, all 19 supported excursions had high-only losses. Depth recovered more than radius per additional hour (paired unconditional advantage 116.5 percentage points per hour, 95% interval 66.1 to 152.0). The broadest tolerance left no losses. These local results are sensitivity analyses rather than the regional ensemble estimate (Tables B8–B9).")
add(a[77],"Coarsening the same fields rapidly reduced spatial support",'Heading 2')
x,y=get('0.25_0'),get('0.25_1')
add(a[77],f"Coarsening the local model retained five baseline columns for only {s['0.25_0']['n5']} or {s['0.25_1']['n5']} of 23 excursions at 0.25°, one at 0.5° and none at 1°, depending on bin origin, compared with 19 on the native grid. Under the primary tolerance, median unmatched mass remained zero in the two-column intersections at 0.25°. Under half tolerance, the paired increase in unmatched high-emissions reference mass at 0.25° was {fmt(x['delta_mass']['median'])} ({fmt(x['delta_mass']['ci95'][0])}–{fmt(x['delta_mass']['ci95'][1])}) or {fmt(y['delta_mass']['median'])} ({fmt(y['delta_mass']['ci95'][0])}–{fmt(y['delta_mass']['ci95'][1])}) percentage points, on {x['paired_coarse']['n']} or {y['paired_coarse']['n']} matched excursions. The paired depth-over-radius efficiency advantage also increased at both origins. Finer-grain horizontal search can therefore reduce apparent losses and change estimated recovery even without changing model or forcing; at larger grains support was sparse (Tables B10–B11).")
change(a[84],"The same-field coarsening experiment shows why the spatial scale of movement matters. Averaging water properties and reducing distinct searchable columns can increase apparent loss and favour vertical over horizontal recovery under restrictive matching. The strong dependence of trip eligibility on grid origin also makes extrapolation from coarse fields to local movement problematic. This isolates a representation effect within one climate trajectory, not the fraction of the CESM-HR–CMIP6 contrast caused by resolution; changes in ocean dynamics, forcing and reference periods remain possible explanations. The regional ensemble addresses coastal opportunity at its own spatial scale rather than predicting the loss experienced on individual chinstrap trips.")
change(a[94],"The key ecological prediction is thus not universally deeper diving. It is a shift in the balance between local vertical searches and longer journeys as prey distributions, environmental breadth and diving capacity change. Climate tracking in a central-place forager may occur without redistribution of the breeding range, making the grain of usable habitat relative to foraging distance important. Our estimates concern environmental opportunity, not prey intake, energetic return or an observed optimal strategy. Simultaneous prey profiles, tracking and chick provisioning could distinguish these alternatives.")
change(a[99],a[99].text+" Same-field coarsening was reproduced in Actions run 50627859936; the code, anonymised excursion inputs, aggregate results and trip-level estimates accompany the supplement.")
# Prevent a short source-licence tail from taking a full page before the figures.
for p in a[106:148]:
 p.paragraph_format.space_after=Pt(0.5)
 p.paragraph_format.line_spacing=1.0
d.save('mina_GCB_manuscript.docx')
b=Document('mina_GCB_biology.docx');assert len(b.paragraphs)==175 and len(b.tables)==11;head(b)
def h(t,l=2):return b.add_heading(t,l)
def body(t):
 p=b.add_paragraph(t,'Normal')
 for run in p.runs:run.font.size=Pt(10.5)
 return p
def tab(title,headers,rows,widths):
 cap=h(title);cap.paragraph_format.keep_with_next=True
 t=b.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
 for c,w in zip(t.columns,widths):c.width=Inches(w)
 for i,values in enumerate([headers]+rows):
  cells=t.rows[0].cells if i==0 else t.add_row().cells
  tr=t.rows[i]._tr.get_or_add_trPr()
  if i==0:tr.append(OxmlElement('w:tblHeader'))
  tr.append(OxmlElement('w:cantSplit'))
  for j,(c,v) in enumerate(zip(cells,values)):
   c.width=Inches(widths[j]);c.text=str(v)
   for p in c.paragraphs:
    p.paragraph_format.space_after=Pt(1);p.paragraph_format.space_before=Pt(0)
    for run in p.runs:run.font.size=Pt(9);run.bold=(i==0)
 return t
h('16   Same-model spatial-grain sensitivity',1)
body("We separated horizontal representation from model identity by reusing the exact native CESM-HR member 003 subset (section 15) and 23 chinstrap excursions, including their deployment grouping, radius, depth and positive time costs. The verified native data and deidentified excursion inputs were frozen before scoring coarsening. We reproduced native support, loss counts, conditional median recovery and unconditional median efficiency contrasts for both loss classes under the local q90, half-q90 and 1.5-q90 tolerances; the original CESM2 tolerance is reported in section 15 but not used here.")
body("The 1,047 native wet reference columns at 25 m, their area weights and historical temperature–salinity distribution remained fixed. Native centres within the 2–100 km frame were assigned to regular angular bins at 0.25°, 0.5° and 1°. For each monthly climatology and depth we averaged potential temperature and salinity separately, using native wet-cell area and an identical common wet mask across all experiments and months. Bins are clipped to the local frame; this is an area-weighted grouping of centre-assigned cells, not conservative remapping at cell edges or a rerun of ocean dynamics. Each bin's access distance is the distance to its reference-depth wet-area centroid. We tested two origins (unshifted and shifted by half a bin on both axes). Near 61°S these angular cells are anisotropic; this comparison does not reproduce the exact CMIP6 model grids.")
body("We held fixed the native 1986–2005 DJF anomaly q90 tolerance and its half and 1.5-times variants, the 2081–2100 RCP futures, baseline trip geometry and 25% expansions. Loss classes were recalculated on each grain at baseline geometry and held fixed between its two expansion alternatives; the denominator of unconditional efficiency was the same native reference mass at every grain. We scored all 23 trips where possible and recorded missing support rather than treating it as total loss. A comparison at each grain used identical trips meeting the same minimum baseline-column count in the native and coarse grids (five primary; two and one sensitivities). Bootstrap intervals of coarse-minus-native differences were based on within-deployment medians and 9,999 within-season deployment resamples (seed 20261220), only with ≥6 deployments and ≥2 seasons. Intervals are descriptive exploratory uncertainty, not independent replication of the climate model.")
labels={'native':'Native 0.1°','0.25_0':'0.25° A','0.25_1':'0.25° B','0.5_0':'0.5° A','0.5_1':'0.5° B','1_0':'1° A','1_1':'1° B'}
rows=[[labels[k],v['cells'],' / '.join(map(str,v['bins_at_10_20km'])),v['n1'],v['n2'],v['n5'],v['added']] for k,v in s.items()]
tab('Table B10. Spatial support for the same 23 excursions',['Grain','Local columns','Within 10 / 20 km','≥1','≥2','≥5','Trips adding columns'],rows,[1.15,.95,1.15,.55,.55,.55,1.65])
body("A = unshifted origin; B = half-bin shift. Support is the number of excursions with enough distinct baseline wet columns; the last column counts increases in column count when radius is extended, including excursions with insufficient baseline support. No five-column comparisons were possible at 1°.")
rows=[]
for g in labels:
 if g=='native':continue
 for tol,lab in [('local_q90','q90'),('local_half','Half')]:
  v=get(g,tol);q=v['paired_coarse'];n=v['paired_native']
  rows.append([labels[g],lab,q['n'],f"{n['loss_n']} / {q['loss_n']}",interval(v['delta_mass']),interval(v['delta_adv'])])
tab('Table B11. Matched-trip differences at the two-column threshold',['Grain','Tolerance','Trips','Loss trips N / C','Δ loss mass (pp)','Δ efficiency advantage (pp/h)'],rows,[.90,.83,.61,1.05,1.58,1.58])
body("N / C = native / coarse. Loss mass is the percentage of all historical reference conditions unmatched under RCP8.5 (high-only plus shared). Efficiency advantage is unconditional depth minus radius gain per added hour. Table entries are medians of coarse-minus-native paired differences, with 95% percentile intervals in brackets; desc. indicates insufficient support for an interval. All three local tolerances, both individual loss classes and the combined high-emissions loss, and all three support thresholds are archived, including conditional recovery fractions and separate absolute gains.")
body("At the primary tolerance, coarse-minus-native median loss and efficiency differences were zero at 0.25° for both grid origins. The half-tolerance comparison had greater unmatched mass at 0.25° for both origins, and a larger depth-over-radius efficiency advantage. At 0.5° the common sample depended strongly on origin; at 1° only one excursion per origin had two columns. Thus grain can change exposure and the apparent utility of vertical relative to horizontal movement, but the result depends on tolerance and cannot identify a universal correction to the regional ensemble. The same-field design controls model identity and forcing and does not isolate dynamical effects of physically running a coarser ocean model.")
body("Reproduction: research/signy_highres/coarsen.py; Actions run 50627859936 used fields from run 50605501898 and verified deidentified costs. The checksummed coarsen_results.json and coarsen_trip_scores.csv contain the full comparisons.")
b.save('mina_GCB_biology.docx')
print('GCB-08r5 complete; abstract words',len(a[3].text.split()),'tables',len(b.tables))
