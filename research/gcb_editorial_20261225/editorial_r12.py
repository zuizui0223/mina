"""Editorial-only revision of the integrated r11 candidate. No new analysis."""
from pathlib import Path
import sys,json,shutil,io
from copy import deepcopy
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches
from docx.text.paragraph import Paragraph
import fitz
from reportlab.platypus import SimpleDocTemplate,Paragraph as RP,Spacer,Table,TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
root=Path(sys.argv[1]);sub=root/'submission';rep=root/'reproduction'/'editorial';rep.mkdir(exist_ok=True)
d=Document(sub/'mina_GCB_manuscript.docx');p=list(d.paragraphs)
assert p[0].text.startswith('Warming erodes') and p[157].text.startswith('Warming-dependent')
title=p[0].text
orig=[x.text for x in p]
def setp(i,t):
 assert len(p[i].runs)==1,(i,len(p[i].runs));p[i].runs[0].text=t
def drop(i):p[i]._p.getparent().remove(p[i]._p)
def move_after(i,anchor):p[anchor]._p.addnext(p[i]._p)
def header(doc):
 for sec in doc.sections:
  for z in sec.header.paragraphs:
   for r in z.runs:r.text=r.text.replace('08r11','08r12')
# Climate first, conditional behavioural mechanism second, ecological plausibility last.
a=p[4]; assert len(a.runs)==5
a.runs[0].text='Climate change can shift familiar water conditions deeper without displacing a breeding colony. For central-place marine predators, this creates a potential alternative to longer foraging trips. We asked how warming changes the value of vertical flexibility. Near the Antarctic Peninsula, almost all temperature–salinity conditions recovered at another depth reappeared deeper, about 21 m below their original layer. Across ten common climate models, the fraction of lost conditions recovered by searching to 100 m declined from 82% at 3°C to 71% at 4°C global warming. With observed Adélie ('
a.runs[2].text=') foraging limits, a 25% depth expansion recovered more high-emissions-only losses than the same radial expansion. In tracked chinstrap ('
a.runs[4].text=') excursions, ten 25%-deeper dives added an estimated 2.9 minutes versus 154 minutes for a 25%-longer round trip. Matched Palmer excursions likewise favoured deeper search for high-emissions-only losses, but not shared losses. Across all 13 models, late-century residual loss increased from 9% under low emissions to 30% under high emissions. Vertical search can therefore offer a low-time-cost response, but its value depends on whether familiar conditions persist at accessible depths. Future prey and realised foraging returns remain untested.'
setp(12,'We tested three linked predictions: familiar conditions are preferentially recovered deeper; given realistic foraging limits, depth and distance have unequal recovery opportunities and time costs; and this potential vertical buffer weakens with warming. We then examined whether observed feeding depths overlap projected recovery depths, treating this as ecological plausibility rather than a test of future prey response.')
setp(15,'The regional, behavioural and prey analyses were exploratory extensions rather than preregistered tests. Geographic support, local recovery scoring, spatial coarsening and Palmer transfer rules preceded their respective scoring. The focal prey depth band and Ross Sea extension were selected after initial results; warming trajectories and cross-pathway diagnostics were added after the late-century analysis. Full decision chronology is retained in the Supporting Information and reproduction record.')
setp(16,'Climate matching and spatial support')
setp(17,'We divided the Antarctic coast into 10-km tiles using the SCAR Antarctic Digital Database (Gerrish, 2020; Gerrish et al., 2026); model fields were aligned to a fixed summer marine frame based on OSI SAF (EUMETSAT OSI SAF, 2025). The broader 27-model surface comparison is documented in the technical archive, not pooled with the 13-model depth analysis.')
drop(18)
setp(19,'We compared calendar-month December–February climatologies for 1995–2014 and future 20-year windows. A fixed historical reference is a marine centre and month within 2–100 km of a coastal anchor. A joint match requires temperature and salinity to fall within their tolerances at the same future location, depth and calendar month.')
setp(20,'The primary model-specific tolerance is one historical annual SD per variable, estimated as the square root of the weighted mean within-centre, within-calendar-month sample variance over the twenty historical years and held constant across depths. These are physical variability scales, not measured biological tolerances.')
setp(21,'We weighted centres and months equally within tiles, then tiles and models equally. Conditional recovery divides recovered mass by the specified lost mass; absolute changes use all references. Tiles overlap, models share ancestry, and deployments may include repeat birds.')
setp(22,'Vertical displacement and warming trajectories')
setp(23,'Thirteen CMIP6 models from ten institutions provided depth fields for 90 of 108 tiles with Pygoscelis breeding records (Oceanites, Inc., 2026). We referenced the native layer nearest 30 m (25–32.21 m), searched wet native levels without vertical interpolation, and retained shared support (at least five centres and 80% of the local frame per summer month). All eastern tiles failed the common-coverage criterion. Sea ice was not included in this depth comparison (SI P1–P2).')
drop(24)
# Preserve scientific-name runs in the original paragraph by setting the existing formatted runs separately below.
p[25].runs[0].text='Signy pressure records supplied 47 Adélie, 118 chinstrap and 11 gentoo ('
p[25].runs[2].text=') deployments (Ratcliffe et al., 2025c, 2025d; Trathan et al., 2025b). Corrected depth q95 (>5 m, 100-m cap) defined each limit. We applied the same Adélie benchmark across regional tiles and evaluated alternative limits, including Cape Crozier records (Ballard et al., 2025; SI P1–P2, Table R1).'
drop(26);drop(27)
setp(28,'For the original 38 Palmer-area tiles we searched within 100 km at the native near-30-m reference layer. For failures recovered somewhere in the upper 100 m, we recorded direction and nearest vertical offset. The adjacent-layer control allowed one immediately shallower and deeper level at identical horizontal candidates (SI P2, Figure S4).')
setp(29,'For these same 38 tiles and fixed support, we scored four 20-year windows (2021–2100) under SSP1-2.6, SSP2-4.5 and SSP5-8.5. We chose the first complete 20-year window from 2015 onward reaching each nominal global warming level (1.5, 2, 3, 4°C above 1850–1900) and compared the ten SSP5-8.5 models reaching all four. We evaluated historical temperature and salinity against WOA23 observed climatologies and examined matching tolerances, model-fit subsets and exploratory paired pathway contrasts (SI sections 17–18).')
# Simplify methods in place, then relocate biological context after behaviour.
setp(30,'Ecological context: observed prey and feeding depths')
setp(31,'We grouped January–February recoveries near Palmer Deep Canyon in 10-m bands and compared these with daily acoustic krill detections and adjacent hydrographic profiles from 2020 (Bernard et al., 2025; Statscewich et al., 2024). The 40 to <50 m band was selected after inspecting the projected recoveries and survey coverage. We compared deployment-level repeated diving and apparent captures in the same depth band at Signy and Monroe/Powell (Oosthuizen et al., 2025; SI sections 1, 9, 12).')
for i in [32,33,34]:drop(i)
setp(35,'Behavioural search opportunity')
setp(36,'We paired Signy GPS and pressure records, requiring a position within five minutes of dive maximum (SI section 1). For proportional expansion we used maximum displacement and submerged-depth q95, retaining limits within 80 km and 80 m so both could expand by 25%. Twelve Adélie and 38 chinstrap records qualified before peak filtering.')
setp(37,'We separately evaluated conditions unmatched only under high emissions and conditions unmatched under both scenarios. The repeated-dive analysis retained 11 Adélie and 38 chinstrap deployments, required at least ten dives reaching a matching depth or deeper, and standardised dive counts and temporal clustering without assuming the dive occurred at the projected matching location (SI sections 3–7).')
setp(38,'Return excursions were bounded by successive fixes within 1 km of Gourlay Point, lasted at least one hour, reached at least 5 km, and met GPS/pressure support criteria. We used the tenth-deepest complete dive peak and maximum displacement as trip limits (SI section 7).')
for i in [39,40,41]:drop(i)
setp(43,'For 23 chinstrap return excursions (19 deployments, three seasons), we estimated the added full-cycle time for ten dives 25% deeper, including following surface recovery, from within-deployment depth–duration relationships. For a 25% greater radius we estimated additional round-trip time from observed outbound and inbound radial velocities. Only supported positive paired costs qualified.')
setp(44,'We matched these trips to the native 0.1° CESM-HR ocean simulations (member 003; Castruccio et al., 2024a, 2024b, 2025; Chang et al., 2026), comparing 1986–2005 against 2081–2100 under RCP4.5 and RCP8.5. At least five wet baseline columns were required. We held reference mass and loss class fixed, used local historical Q90 absolute monthly anomalies, and summarised paired recovery per additional hour by deployment with season-stratified intervals (SI section 15).')
setp(45,'We transferred the same cost and local recovery design to six seasons of Palmer tracking data (Cimino, 2026), using deployment-specific colony proxies and colony-local ocean fields. Twenty-two excursions had paired costs; eleven met native-column support (SI section 19).')
setp(46,'We tested spatial representation by coarsening the same native CESM-HR fields (0.25°, 0.5°, 1°; two bin origins), holding historical references, matching tolerance, forcing, trip limits and costs fixed (SI section 16).')
setp(47,'An exploratory consecutive-day test related chinstrap dive maxima to GLORYS12V1 mixed-layer thickness under two clock assumptions and season-stratified resampling (SI section 10).')
drop(48)
# Move prey methods to end of methods.
move_after(30,47);move_after(31,30)
# Main results: physical displacement -> warming -> movement -> observed biology.
setp(51,'Under high emissions in the 38-tile comparison, searching to 100 m recovered 58.5% of conditions lost from the near-30-m layer. Of the recovered conditions, 99.9% matched exclusively deeper; the mean minimum vertical offset was 21.0 m (Fig. 1).')
setp(52,'The direction persisted under equal adjacent-layer opportunity: 11.14% of all historical combinations matched only below and 0.03% only above under high emissions; eleven models favoured the lower layer and two tied. Lower-only matches were almost always cooler and saltier than the future reference layer (SI Fig. S4).')
setp(68,'The vertical buffer declines as warming increases')
setp(74,'In ten common models, near-30-m loss increased from 35.0% at approximately 3°C to 56.1% at 4°C global warming. Searching to 100 m recovered 82.0% and 70.8% of that loss, respectively; the residual rose from 6.3% to 16.4% of all historical conditions (Fig. 2a). Across all 13 models, late-century residual loss was 9.0%, 14.2% and 29.5% under low, moderate and high emissions (Fig. 2b). The 3–4°C contrast persisted across matching tolerances and the lower-error five-model subset, but its magnitude varied (SI section 17).')
setp(69,'Across 90 regional breeding tiles, observed Adélie limits left 13.5% unmatched under moderate emissions, versus 35.7% under high emissions and 17.7% when the latter search extended to 100 m. The higher-emissions gain from depth also held in the smaller Ross Sea comparison using local dive limits (SI Table R1, Fig. S20).')
for i in [70,71,72,73]:drop(i)
setp(75,'Near-layer losses also varied at similar global warming, but paired pathway and calendar comparisons did not establish a general ocean-response lag (SI section 18).')
# move warming paragraphs ahead of movement
move_after(68,52);move_after(74,68);move_after(69,74);move_after(75,69)
setp(58,'Vertical opportunity and time costs depend on what is lost')
drop(59)
setp(60,'With observed Adélie search limits, depth expansion recovered 36.4% of high-emissions-only losses, versus 8.2% for radius expansion; gains for shared losses were 2.4% and 2.5% (Fig. 3a). Chinstraps showed the same qualitative pattern, including repeated-dive and effort-standardised comparisons (SI Figs B2, E1–E2).')
for i in [61,62,63]:drop(i)
setp(64,'Across 23 Signy chinstrap excursions, ten 25%-deeper dives added an estimated median 2.9 min, all qualifying cycles 32.5 min, and a round trip 25% farther 154 min (Fig. 3b). Nineteen passed native-grid support; 17 had no high-only loss at the primary local tolerance. The other two recovered all such losses by depth and none by radius.')
setp(65,'At half the primary tolerance, all 19 supported trips had high-only losses and the median paired ten-cycle advantage for depth was 116.5 percentage points per added hour (95% interval 66.1–152.0). The broadest tolerance yielded no losses (SI Tables B8–B9).')
setp(66,'Palmer replicated the time asymmetry among 13 Adélie and nine gentoo excursions (Fig. 3b). Among eleven native-grid-supported excursions, median depth recovery of high-only losses was 48.2% in each species versus 2.2% and 0% by radius, respectively. Even deepening all qualifying dives, median time-normalised gains favoured depth for high-only losses but radius for shared losses (Fig. 3c; SI Table S19). The species/colony samples differ and stricter GPS screening leaves insufficient support.')
setp(67,'Coarsening the same ocean fields reduced five-column support from 19 Signy trips at native grain to 3–6 at 0.25°, one at 0.5° and none at 1°. At half tolerance, coarse fields increased apparent high-emissions loss and depth advantage (SI Tables B10–B11).')
# Move prey block to end, retain nulls.
setp(53,'Observed feeding depths overlap the projected recovery band')
setp(54,'Near Palmer Deep Canyon, 36.7% of pooled recoveries and an average 16.6% of daily acoustic krill detections fell at 40 to <50 m (Fig. 4a,b). The most frequent recovery band varied with model weighting, and swarm-depth water was generally cooler and saltier than at 30 m, a contrast also common across the survey area (Fig. 4c).')
setp(55,'At Signy, 111 of 150 deployments recorded at least ten dive maxima in this depth band within 50 km (Fig. 4d). At Monroe and Powell, 28 of 34 chinstraps entering the band made apparent captures there on multiple dives; 45.5% of captures occurred on dives reaching at least 50 m. Rate comparisons did not establish depth preference (SI Tables B4–B5).')
drop(56)
setp(57,'These observations span different places and periods. Consecutive-day changes in mixed-layer depth did not clearly predict dive depth under either clock assumption (SI Tables B6–B7). Neither the prey data nor the dive records establish future prey tracking.')
move_after(53,67);move_after(54,53);move_after(55,54);move_after(57,55)
# Discussion: no repetition of all numbers, one concept per paragraph.
setp(77,'The direction of climate tracking matters for central-place foragers. An environmental shift within the same horizontal foraging ground can alter the depth of each dive without increasing the distance to the colony. Our adjacent-layer control shows the predominance of deeper analogues is not simply a consequence of offering more candidate depths below the reference layer.')
setp(78,'Yet the vertical buffer depends on the starting geometry. Equal proportional changes in regional depth cap and radius sometimes favoured horizontal search (SI section 17). The relevant constraint is the joint configuration of accessible analogues and the costs of reaching them, not an intrinsic superiority of depth.')
setp(79,'Spatial grain changes that configuration: coarse fields reduce distinct searchable columns and can overstate loss and the value of depth under restrictive matching. The same-field test isolates a representation effect, not the full difference between CESM-HR and CMIP6 dynamics, forcing or reference periods. Regional opportunity cannot be assigned directly to individual excursions.')
setp(80,'Optimal-diving and central-place theory describe a nested budget: commuting is paid once per trip, and depth on every dive. Signy and Palmer show that deepening dives can cost less time even after repeated cycles. But a cheap dive has little compensatory value when familiar water lies outside the vertical envelope, as illustrated by shared losses at Palmer. This is a directional opportunity–cost trade-off, not a demonstrated optimal strategy or energy gain.')
setp(81,'Feeding at a particular depth need not coincide with maximum dive depth; apparent captures above dive bottoms show why water-column use matters. The prey-depth band was selected after viewing projections, and prey, penguins and hydrography were observed at different sites and times.')
setp(82,'The unresolved ecological link is whether profitable prey track displaced water, accumulate at boundaries or cross them. Gentoo penguins near Palmer used broader breeding schedules and foraging depths (Cimino et al., 2026), motivating within-colony comparisons of behavioural breadth and compensation. Our small, GPS-sensitive transfer does not rank species, and the mixed-layer test did not establish a direct behavioural response.')
setp(83,'Warming increases the mass of displaced conditions while eroding the fraction recoverable by deepening the search. This creates a progressive constraint on compensation, rather than an identified biological threshold. Historical model error and environmental matching breadth alter its magnitude, and similar global warming does not uniquely specify local exposure. Lower emissions retain more opportunity even when vertical flexibility is allowed.')
setp(84,'If prey track displaced water and rewards offset the longer underwater commute, parents should retain horizontal patches while adjusting dive depths and residence time (Charnov, 1976; Houston & Carbone, 1992). If profitable prey exceed diving capacity, longer excursions or lower provisioning may follow. Simultaneous prey profiles, tracking and chick provisioning can distinguish these predictions.')
drop(85)
# Reorder figures with their captions. Original Fig 4 is preserved as supplemental map and archived image evidence.
# Generate integrated Fig 3 from the frozen aggregate and verified trip rows.
pal=pd.read_csv(root/'reproduction/integrated/palmer_trip_recovery.csv')
trip=pd.read_csv(root/'reproduction/integrated/trip_inputs.csv')
med=trip.groupby(['species','deployment'])[['extra_depth_10_min','extra_depth_all_min','extra_radius_min']].median().groupby('species').median()
palm=pal.query("native_base>=5 and tolerance=='local_q90'")
assert palm.trip.nunique()==11
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,axs=plt.subplots(3,1,figsize=(6.3,7.35),layout='constrained',gridspec_kw={'height_ratios':[1,1.22,1]})
teal='#23847F';ochre='#BD7E32'
ax=axs[0];x=np.arange(2);ax.bar(x-.18,[36.4,2.4],.34,color=teal,label='Depth +25%');ax.bar(x+.18,[8.2,2.5],.34,color=ochre,label='Radius +25%')
for bars in ax.containers:ax.bar_label(bars,fmt='%.1f',padding=2,fontsize=8)
ax.set(xticks=x,xticklabels=['High-only losses','Shared losses'],ylim=(0,46),ylabel='Loss recovered (%)');ax.set_title('a  Regional opportunity | 12 Adélie deployments, 13 models',loc='left',fontweight='bold',fontsize=10);ax.legend(frameon=False,loc='upper right',fontsize=8)
ax=axs[1];tt=np.array([[2.9,32.5,154],[*med.loc['ADPE']],[*med.loc['GEPE']]])
for i,y in enumerate([2,1,0]):
 ax.plot(tt[i,[0,2]],[y,y],color='#D5DCE0',lw=2,zorder=1)
 for j,(color,mk) in enumerate([(teal,'o'),(teal,'s'),(ochre,'D')]):
  ax.scatter(tt[i,j],y,c=color,marker=mk,s=37,zorder=2,label=['Ten deeper cycles','All deeper cycles','Longer return trip'][j] if i==0 else None)
  ax.annotate(f'{tt[i,j]:.1f}',(tt[i,j],y),xytext=(0,7),textcoords='offset points',ha='center',fontsize=8)
ax.set_xscale('log');ax.set(xlim=(1.7,250),ylim=(-.45,2.65),yticks=[2,1,0],yticklabels=['Signy chinstrap (23)','Palmer Adélie (13)','Palmer gentoo (9)'],xlabel='Added time (min; log scale)');ax.set_title('b  Time budget | observed excursions',loc='left',fontweight='bold',fontsize=10);ax.legend(frameon=False,loc='lower right',fontsize=7.5,ncol=3,bbox_to_anchor=(1,-.03))
ax=axs[2];y=[3,2,1,0]
labels=[];vals=[]
for sp in ['ADPE','GEPE']:
 for st in ['onlyH','shared']:
  s=palm[(palm.species==sp)&(palm.status==st)];vals.append(s.adv_allcycles.median());labels.append(('Adélie' if sp=='ADPE' else 'Gentoo')+(' high-only' if st=='onlyH' else ' shared'))
ax.axvline(0,color='#576570',lw=.8)
for yy,va in zip(y,vals):
 ax.hlines(yy,0,va,color=teal if va>0 else ochre,lw=3);ax.scatter(va,yy,color=teal if va>0 else ochre,s=30);ax.annotate(f'{va:+.2f}',(va,yy),xytext=(5 if va>0 else -5,0),textcoords='offset points',ha='left' if va>0 else 'right',va='center',fontsize=8)
ax.set(yticks=y,yticklabels=labels,xlim=(-3.4,15.5),ylim=(-.5,3.5),xlabel='Depth minus radius recovery per added hour (pp/h)');ax.set_title('c  Modelled recovery per hour | 11 Palmer excursions',loc='left',fontweight='bold',fontsize=10)
fig.savefig(root/'Figure3_integrated.png',dpi=350);fig.savefig(root/'Figure3_integrated.pdf');plt.close(fig)
# Preserve original Fig 4 embedded chart as an archival image. Use existing map in reviewer SI.
def extract(idx,file):
 blip=p[idx]._p.xpath('.//a:blip')[0];rel=blip.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
 file.write_bytes(d.part.related_parts[rel].blob)
extract(150,rep/'r11_Figure4ab.png');extract(153,rep/'r11_Figure4cd.png')
# Keep old Figure 3 details in reproduction, original figure file remains intact.
setp(155,'Figure 2')
setp(157,orig[157])
# move Figure 2 warming group after Fig1
move_after(155,142);move_after(156,155);move_after(157,156)
# move old Fig3 ahead of old prey figure (renumber prey).
move_after(146,157);move_after(147,146);move_after(148,147)
p[147].clear();p[147].alignment=1;p[147].add_run().add_picture(str(root/'Figure3_integrated.png'),width=Inches(5.65))
setp(148,'Directional recovery and costs. (a) Regional conditional recovery for paired 25% extensions (12 Adélie deployments, 13 models). Groups denote conditions lost under high emissions only or both medium and high emissions, evaluated under high emissions. (b) Deployment-weighted median estimated added times; Signy and Palmer are separate samples. (c) Palmer native CESM-HR, primary local tolerance, five-column support: median paired unconditional difference in recovery per added hour if all qualifying cycles are deepened (six Adélie, five gentoo excursions). Positive values favour depth, negative radius. The regional SSP and local RCP estimates are separate, and (a) and (b) are not divided by each other. Time is not energy or prey gain; see SI sections 15 and 19.')
setp(143,'Figure 4')
# old Fig4 pages removed, underlying maps and source chart retained
for i in [149,150,151,152,153,154]:drop(i)
header(d)
d.save(sub/'mina_GCB_manuscript.docx')
# Concise cover answers and accurate title.
c=Document(sub/'mina_GCB_cover_letter.docx')
c.paragraphs[3].runs[0].text='How does warming alter the value of vertical foraging flexibility for colony-bound predators when depth and distance differ in environmental opportunity and time costs?'
c.paragraphs[5].runs[0].text='Almost all recovered conditions reappeared deeper. Tracking-based costs favour vertical search, and matched local climate comparisons show that the advantage depends on which conditions are lost. Recovery to 100 m declines from 82% to 71% of loss between 3°C and 4°C warming.'
header(c);c.save(sub/'mina_GCB_cover_letter.docx')
# Preserve r11 manuscript wording and relocation index for traceability, not an extra reviewer document.
(rep/'r11_original_paragraphs.json').write_text(json.dumps(orig,ensure_ascii=False,indent=2)+'\n')
(rep/'relocation.md').write_text('''# Editorial crosswalk
- Old Fig 5 → Fig 2 (warming); old Fig 2 → Fig 4 (feeding context); Fig 3 rebuilt with matched Palmer results. Old Fig 4a,b archived here; maps retained as Fig S20. No data re-scoring.
- Repeated-dive magnitude, effort randomisation and within-excursion contrast: SI sections 3–7, Figs E1–E2.
- Coarsening detail: SI section 16 and Tables B10–B11.
- Regional species, local depth/gain and radius support: SI P2, Table R1, original technical archive.
- Mixed-layer null and prey-rate comparisons: SI Tables B4–B7.
- All removed wording retained in r11_original_paragraphs.json; original technical archive unchanged.
''')
# SI: updated cover, climate-first grouping, preserved original section labels, fresh headers and pagination.
styles=getSampleStyleSheet();styles['BodyText'].fontSize=10;styles['BodyText'].leading=14
styles['Heading1'].fontSize=16;styles['Heading2'].fontSize=12
def rp(t,style='BodyText'):return RP(t,styles[style])
cover=rep/'SI_cover.pdf'
story=[rp('Supporting Information','Heading1'),rp(title,'Heading2'),rp('Reviewer companion to GCB-08r12. Original section and table identifiers are retained; evidence from different reference populations is never pooled.'),Spacer(1,12),rp('Climate and regional support','Heading2'),rp('P1–P2 Climate matching and regional sensitivity — pp. 2–3'),rp('17 Warming trajectories; WOA23 evaluation; tolerance and geometry — pp. 4–5'),rp('18 Paired pathway and calendar-window diagnostics — p. 6'),Spacer(1,8),rp('Behavioural and prey evidence','Heading2'),rp('Sections 1–16 Signy, prey and feeding analyses; time budgets and coarsening — pp. 7–27'),rp('19 Palmer independent archive and paired recovery — p. 28'),Spacer(1,8),rp('Additional regional and repeated-dive exhibits','Heading2'),rp('Figure S4, Table R1 and Figures E1–E2 — pp. 29–32'),rp('Figure S20 Regional geography — p. 33'),Spacer(1,10),rp('Reproduction and transparency','Heading2'),rp('The unabridged 76-page technical archive, original detailed tables, archived r11 Figure 4a,b and exact model/trip summaries remain in reproduction. The index identifies S6 store versions and S7 experiment citations; original source rights and permanent DOI require author approval. Sensitivities and nonpositive tests are retained, not omitted.')]
SimpleDocTemplate(str(cover),pagesize=A4,leftMargin=52,rightMargin=52,topMargin=66,bottomMargin=58).build(story)
old=sub/'mina_GCB_supporting_information.pdf';src=fitz.open(old);assert len(src)==32
out=fitz.open();cv=fitz.open(cover);out.insert_pdf(cv);cv.close()
order=[1,2,28,29,30,*range(3,24),31,24,25,26,27]
assert len(order)==31
for idx in order:
 out.insert_pdf(src,from_page=idx,to_page=idx)
# Geographic map from exact archived original, with its old caption.
pg=out.new_page(width=A4[0],height=A4[1]);pg.insert_text((49,68),'Figure S20. Regional geography',fontsize=13,fontname='hebo')
pg.insert_image(fitz.Rect(39,88,556,525),filename=str(rep/'r11_Figure4cd.png'),keep_proportion=True)
cap=orig[154].replace('Geographic variation','Geographic variation (panels c,d of archived r11 Figure 4)')
pg.insert_textbox(fitz.Rect(49,535,546,755),cap,fontsize=10,fontname='helv',lineheight=1.3)
assert len(out)==33
# Remove version labels and stale footer/page IDs only (never data/body).
for ix,page in enumerate(out):
 if 0<ix<32:
  for b in page.get_text('blocks'):
   if len(b)<7 or b[6]!=0:continue
   s=b[4].strip();top=b[1]<48;bottom=b[3]>page.rect.height-55
   oldhead=top and any(x in s for x in ['GCB 08r8','GCB DRAFT 08r6','REGIONAL APPENDIX 06','Supporting Information v0.23'])
   oldfoot=bottom and (s.startswith(('SI |','GCB-08r10','GCB-08r11','Penguin diving and local ocean','Author-review draft')) or s.isdecimal())
   if oldhead or oldfoot:
    r=fitz.Rect(b[:4]);r.x0-=1;r.x1+=1;r.y0-=.5;r.y1+=.5
    page.add_redact_annot(r,fill=(1,1,1))
  page.apply_redactions(images=0,graphics=0,text=0)
 page.insert_text((40,24),'GCB-08r12 / Supporting Information',fontsize=8,color=(.24,.34,.39))
 page.insert_textbox(fitz.Rect(page.rect.width-135,page.rect.height-24,page.rect.width-40,page.rect.height-8),f'SI | {ix+1} / {len(out)}',fontsize=8,align=2,color=(.24,.34,.39))
# Align SI cross-references after reordering main figures. Keep archival labels explicit.
for idx, pairs in {5:[('Figure 5','Figure 2')],13:[('main Fig. 2d','main Fig. 4d')],18:[('main Fig. 4','Fig. S20')],19:[('Fig. 2a','Fig. 4a'),('Fig. 2b','Fig. 4b'),('Fig. 2c','Fig. 4c'),('Fig. 2d','Fig. 4d')]}.items():
 page=out[idx]; patches=[]
 for oldref,newref in pairs:
  hits=page.search_for(oldref);assert hits,(idx,oldref)
  for rect in hits:
   for b in page.get_text('dict')['blocks']:
    for line in b.get('lines',[]):
     for span in line['spans']:
      if fitz.Rect(span['bbox']).intersects(rect) and oldref in span['text']:
       patches.append((rect,newref,span['size'],span['origin'][1]));break
   page.add_redact_annot(rect,fill=(1,1,1))
 page.apply_redactions(images=0,graphics=0,text=0)
 for rect,repl,size,baseline in patches:
  page.insert_text((rect.x0,baseline),repl,fontsize=size,fontname='helv')
out.set_toc([[1,'Contents',1],[1,'Climate matching and regional support',2],[1,'Warming and observational evaluation (17)',4],[1,'Paired pathway contrasts (18)',6],[1,'Biological analyses (1–16)',7],[1,'Palmer transfer (19)',28],[1,'Additional evidence',29],[2,'Regional geography (S20)',33]])
tmp=sub/'si_r12_tmp.pdf';out.save(tmp,garbage=3,deflate=True);out.close();src.close();tmp.replace(old)
manifest=json.loads((root/'SI_MANIFEST.json').read_text());manifest['reviewer_pages']=33;manifest['changes'].append('r12 climate-first SI ordering, unified headings and pagination, geographic map; original evidence preserved. Main figures reduced to four.')
(root/'SI_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
