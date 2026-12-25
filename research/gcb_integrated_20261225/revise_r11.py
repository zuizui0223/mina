"""Integrate verified Palmer same-trip evidence and exploratory paired warming-path diagnostic into r10."""
from pathlib import Path
from copy import deepcopy
import sys, json, hashlib, shutil
import pandas as pd
from docx import Document
from docx.text.paragraph import Paragraph
from reportlab.platypus import SimpleDocTemplate, Paragraph as RP, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader,PdfWriter
root=Path(sys.argv[1]);pal=Path(sys.argv[2]);diag=Path(sys.argv[3]);sub=root/'submission'
rep=root/'reproduction'/'integrated';rep.mkdir(exist_ok=True)
for f in ['palmer_recovery_summary.json','palmer_trip_recovery.csv','PROTOCOL.md','score.py','trip_inputs.csv','colony_centres.json','source_sha256.txt']:shutil.copy2(pal/f,rep/f)
for f in ['path_model_pairs.csv','path_summary.csv']:shutil.copy2(diag/f,rep/f)
p=pd.read_csv(pal/'palmer_trip_recovery.csv');q=p.query("native_base>=5 and tolerance=='local_q90'")
assert p.trip.nunique()==22 and q.trip.nunique()==11 and len(p)==220
assert q.groupby(['species','status']).trip.nunique().tolist()==[6,6,5,5]
assert q.query("status=='onlyH'").groupby('species').D_pct.median().round(2).tolist()==[48.23,48.23]
assert q.query("status=='onlyH'").groupby('species').adv_allcycles.median().round(2).tolist()==[12.95,5.92]
ds=pd.read_csv(diag/'path_summary.csv')
v=ds.query("comparison=='low_2061_vs_2081' and subset=='all_common'").iloc[0]
assert v.n==13 and abs(v.baseline_loss_mean_delta-.073279985)<1e-7
doc=Document(sub/'mina_GCB_manuscript.docx'); orig=list(doc.paragraphs)
def get(prefix):
 ps=[p for p in orig if p.text.startswith(prefix)]
 assert len(ps)==1,(prefix,len(ps));return ps[0]
def replace(prefix,t):
 p=get(prefix);assert len(p.runs)==1;p.runs[0].text=t
def add_after(prefix,t):
 p=get(prefix);new=deepcopy(p._p);p._p.addnext(new);q=Paragraph(new,p._parent);assert len(q.runs)==1;q.runs[0].text=t
def extend(prefix,t):
 p=get(prefix);assert len(p.runs)==1;p.runs[0].text+=t
def header(d):
 for sec in d.sections:
  for p in sec.header.paragraphs:
   for r in p.runs:r.text=r.text.replace('08r10','08r11')
title='Warming erodes the potential for vertical climate buffering in breeding penguins'
replace('Vertical foraging flexibility can partly buffer',title)
a=orig[4];assert len(a.runs)==5
a.runs[0].text='Breeding penguins are tied to colonies but can respond to changing ocean conditions by travelling farther or diving deeper. We asked when vertical flexibility could buffer climate exposure. Near the Antarctic Peninsula, 99.9% of recovered temperature–salinity conditions reappeared exclusively deeper, on average 21 m below the former layer. With observed Adélie ('
a.runs[2].text=') foraging limits, a 25% depth expansion recovered more high-emissions-only losses than the same radial expansion (36.4% versus 8.2%). In tracked chinstrap ('
a.runs[4].text=') excursions, ten 25%-deeper dives added an estimated 2.9 minutes versus 154 minutes for a 25%-longer round trip. At Palmer, paired time and high-resolution environmental estimates likewise favoured deeper search for high-emissions-only losses in both Adélie and gentoo penguins, but not for losses shared across emissions scenarios. Across ten common CMIP6 models, the fraction of lost conditions recovered to 100 m declined from 82% at 3°C to 71% at 4°C warming. Across 13 models, late-century residual loss rose from 9% to 30% between low and high emissions. Central-place and optimal-diving theory link the value of vertical flexibility to the direction of environmental displacement and asymmetric movement costs. Warming can erode that buffer even where deeper search is inexpensive. Future prey distributions and realised foraging returns remain untested.'
extend('We extended an initial comparison',' Palmer transfer rules preceded its recovery scoring; comparisons of similar global warming across windows were added after inspecting the trajectories.')
extend('To trace warming-dependent exposure',' We also compared paired model results between early crossing and late low-emissions windows to explore whether global warming alone summarises local exposure; the comparison is descriptive because forcing paths and time covary (SI section 18).')
replace('Time budgets and native-grid recovery at Signy','Time budgets and native-grid recovery at Signy and Palmer')
add_after('We evaluated both expansions','We transferred the same excursion and cost definitions to an independent six-season Adélie and gentoo tracking archive near Palmer (Cimino, 2026), using checked deployment-specific colony proxies rather than one fixed colony coordinate. Twenty-two excursions met paired cost criteria. We scored the same native CESM-HR experiments at each colony, holding local historical reference mass and matching tolerance fixed; eleven excursions met five-column support (SI section 19).')
replace('Supporting Information contains the focal methods','Supporting Information contains the focal methods, sensitivity analyses and source index. The unabridged technical archive retains earlier physical and regional diagnostics and the broader Antarctic surface comparison. Sections 15–19 detail local time budgets, spatial grain, warming trajectories and the Palmer transfer.')
add_after('With half the primary tolerance','At Palmer, the estimated time asymmetry extended to 13 Adélie and nine gentoo excursions. For the 11 excursions with five native baseline columns, median depth recovery of conditions lost only under RCP8.5 was 48.2% in both species, versus 2.2% (Adélie) and 0% (gentoo) for widening radius. The median depth advantage per additional hour remained positive when all qualifying dives were deepened. In contrast, median depth recovery of conditions lost under both scenarios was zero in both species, whereas radius recovered small fractions (SI Table S19). These local estimates are not species effects; stringent alternative GPS screening left insufficient support and colony and seasonal compositions differed.')
add_after('At the fixed near-30-m reference','Under SSP1-2.6, mean global warming changed little between 2061–2080 and 2081–2100 (−0.007°C), while reference-layer loss increased by 7.3 percentage points. The median paired change was only 0.7 points, and the increase was strongly concentrated in two models; paired first-crossing comparisons near 2°C also varied (SI section 18). Global warming alone does not specify local environmental exposure, but these contrasts cannot identify an ocean-response lag.')
extend('Central-place and optimal-diving theory suggest',' The Palmer transfer illustrates the other side of this constraint: low time costs do not confer a recovery advantage when familiar water lies beyond the vertical search envelope. The relevant prediction is conditional on the distribution of lost conditions, not on species identity or deeper diving per se.')
extend('The warming trajectories reveal why',' Different dates and forcing histories at similar global mean warming can also expose colonies to different local conditions; the paired comparisons motivate tests of regional ocean memory without establishing a lag mechanism.')
extend('Published video annotations',' The Palmer tracking archive is available at https://doi.org/10.15784/602035 (Cimino, 2026). Only derived excursion summaries are reproduced here.')
ref=get('Cimino, M. A., Benoit-Bird')
new=deepcopy(ref._p);ref._p.addprevious(new);pnew=Paragraph(new,ref._parent);pnew.runs[0].text='Cimino, M. (2026). Adelie and gentoo penguin foraging data near Palmer Station, Antarctica [Data set]. U.S. Antarctic Program Data Center. https://doi.org/10.15784/602035'
header(doc);doc.save(sub/'mina_GCB_manuscript.docx')
d=Document(sub/'mina_GCB_cover_letter.docx');d.paragraphs[1].runs[0].text=title
d.paragraphs[5].runs[0].text='Recovered conditions overwhelmingly reappeared deeper. Estimated deeper-search time was substantially lower than longer travel. Matched Palmer and Signy excursions link time to accessible environmental opportunity. Recovery to 100 m declined from 82% to 71% of lost conditions between 3°C and 4°C warming.'
header(d);d.save(sub/'mina_GCB_cover_letter.docx')
# Two brief SI pages; detailed model and trip rows in reproduction, not additional main figures.
styles=getSampleStyleSheet();styles['BodyText'].fontSize=9.5;styles['BodyText'].leading=13
styles['Heading2'].fontSize=12;story=[]
def para(t):story.append(RP(t,styles['BodyText']))
def head(t):story.append(RP(t,styles['Heading2']))
def tab(rows,widths):
 t=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E6EDF0')),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),4),('ALIGN',(1,1),(-1,-1),'RIGHT'),('LINEBELOW',(0,0),(-1,0),.5,colors.grey),('LINEBELOW',(0,-1),(-1,-1),.5,colors.grey)]));story.extend([t,Spacer(1,8)])
head('18. Exploratory pathway and calendar-window comparisons')
para('We used the same 38 reference tiles, model, historical reference near 30 m and SD1 tolerance, and compared model-level means rather than pooled tiles. Three comparisons were made after viewing Figure 5: high-emissions first 2°C crossing versus late low emissions; low emissions 2061–2080 versus 2081–2100; and first 2°C crossings under high versus low emissions. We retained all common models and separately considered absolute global warming differences no greater than 0.1, 0.2, 0.25 and 0.5°C. The subsets are descriptive, not a test of ocean memory; different forcing and times are confounded.')
para('Table S18. Later or low-emissions value minus the earlier or high-emissions value. Loss differences are percentage points (pp); results for all common models and models within 0.1°C are shown.')
rows=[['Comparison','n','Δ warming °C','Δ near 30 m pp','Median pp','Δ 100 m pp']]
names={'high_first2_vs_low_late':'High first 2°C → low late','low_2061_vs_2081':'Low 2061–80 → 2081–2100','high_vs_low_first2':'High → low first 2°C'}
for comp,name in names.items():
 for tag,lab in [('all_common',''),('abs_delta_T_le_0.1',' (≤0.1°C)')]:
  r=ds[(ds.comparison==comp)&(ds.subset==tag)].iloc[0]
  rows.append([name+lab,str(r.n),f'{r.warming_mean_delta:+.3f}',f'{100*r.baseline_loss_mean_delta:+.2f}',f'{100*r.baseline_loss_median_delta:+.2f}',f'{100*r.residual_depth100_mean_delta:+.2f}'])
tab(rows,[162,25,65,80,60,70])
para('For late low emissions, seven of 13 paired models increased near-30-m loss (three increased residual loss at 100 m). CESM2 and FGOALS-g3 contributed +53.2 and +37.3 pp of near-layer loss, respectively. Omitting these two after inspection leaves a mean change of +0.43 pp at the reference layer and −1.18 pp at 100 m. Only two models met the 0.1°C criterion in the high first-crossing versus late-low comparison, and neither showed increased loss. Thus similar global means do not imply identical local conditions; model composition, forcing history, internal variability and local physical change cannot be separated here. Model-level absolute values, all matching windows and leave-one-out summaries are retained in the reproduction directory.')
story.append(PageBreak())
head('19. Palmer independent tracking archive and paired recovery')
para('Cimino (2026; DOI 10.15784/602035), all seven file MD5 values verified, 241 keyed deployments across six seasons. We applied adjacent-fix GPS screening as in the earlier Signy code and checked first/last positions within 30 minutes of deployment/recovery and within 1 km of one another. Depth was recorded in metres (GMT timestamps). We used colony-specific native 0.1-degree CESM-HR member 003, 1986–2005 versus 2081–2100, RCP4.5/8.5, 60 DJF monthly fields per variable/experiment, identical matching and positive costs on each trip. KMT excludes dry SALT sentinel values consistently. Twenty-two paired excursions supported cost estimation (13 Adélie, nine gentoo); 11 met five-column baseline support, each from a different deployment, all opening additional columns when radius increased.')
para('The deployment-weighted median times for ten 25%-deeper cycles, all qualifying cycles and 25% farther return journeys were 2.65, 20.53 and 54.33 min (Adélie) and 2.36, 17.64 and 74.51 min (gentoo). Stricter whole-trip GPS speed screening (>5 m/s) retained one gentoo excursion and no Adélie, so the transfer is conditional on the adjacent-fix rule. The 80 m depth support bound disproportionately excluded gentoo excursions. Calendar and colony compositions differed; breeding stage was unavailable.')
para('Table S19. Primary local Q90 tolerance, five-column support. Conditional recovery is percent of initially lost mass (nonzero losses); efficiency is median unconditional depth-minus-radius recovery in percentage points of all references per additional hour, including zero-loss trips.')
rows=[['Species / loss group','Trips / loss','Depth / radius %','10 cycles pp/h','All cycles pp/h']]
for sp,stat in [('ADPE','onlyH'),('GEPE','onlyH'),('ADPE','shared'),('GEPE','shared')]:
 x=q[(q.species==sp)&(q.status==stat)];lost=x[x.mass>0]
 rows.append([('Adélie' if sp=='ADPE' else 'Gentoo')+(' high-only' if stat=='onlyH' else ' shared'),f'{len(x)}/{len(lost)}',f'{lost.D_pct.median():.2f} / {lost.R_pct.median():.2f}',f'{x.adv.median():.2f}',f'{x.adv_allcycles.median():.2f}'])
tab(rows,[119,65,97,91,90])
para('The exploratory season-stratified 95% intervals for the ten-cycle high-only advantage were 0 to 320.81 pp/h (Adélie) and 19.56 to 53.27 pp/h (gentoo); the latter is based on only five deployments. High-only median advantage remained positive across the half, broad and common tolerance variants and minimum 2/10-column support. Excluding 2024 left one Adélie excursion and reversed its high-only direction. Gentoo shared losses showed a small positive ten-cycle median under half tolerance, but the all-cycle median remained negative. Within-colony Biscoe support is one Adélie and five gentoo trips, insufficient for species differences. Full scores (220 rows), exploratory intervals and original protocol are in the reproduction directory (Actions 51737638692 and 51737661095, artifacts 17828988592 and 17830380909); the study does not measure future prey or realised energy return.')
def footer(can,d):
 can.setFont('Helvetica',8);can.setFillColor(colors.HexColor('#53616C'));can.drawString(49,28,'GCB-08r11 | Supporting Information');can.drawRightString(A4[0]-49,28,str(30+d.page))
ext=rep/'integrated_SI_extension.pdf'
SimpleDocTemplate(str(ext),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=44,bottomMargin=47).build(story,onFirstPage=footer,onLaterPages=footer)
old=sub/'mina_GCB_supporting_information.pdf'; assert len(PdfReader(old).pages)==30
wr=PdfWriter();wr.append(str(old));wr.append(str(ext));tmp=sub/'SI_tmp.pdf';wr.write(str(tmp));tmp.replace(old)
manifest=json.loads((root/'SI_MANIFEST.json').read_text());manifest['reviewer_pages']=len(PdfReader(old).pages);manifest['changes'].append('r11 integrates Palmer same-trip independent tracking and paired exploratory pathway diagnosis; no extra main figures.')
(root/'SI_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
