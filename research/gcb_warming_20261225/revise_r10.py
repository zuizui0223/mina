"""Build GCB-08r10 from hash-verified r9 and completed warming aggregate.
Run after aggregate_complete.py; original r9 remains intact.
"""
from pathlib import Path
from copy import deepcopy
import sys, json, hashlib
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from docx import Document
from docx.text.paragraph import Paragraph
from docx.shared import Inches
from reportlab.platypus import SimpleDocTemplate, Paragraph as RP, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader,PdfWriter

root=Path(sys.argv[1]); data=Path(sys.argv[2]); sub=root/'submission'; rep=root/'reproduction'
a=pd.read_csv(data/'gwl_10.csv').set_index('label')
b=pd.read_csv(data/'calendar_13.csv').set_index(['scenario','label'])
g=pd.read_csv(data/'gwl_model.csv')
c=pd.read_csv(data/'calendar_model.csv')
w=pd.read_csv(data/'woa_13.csv')
e=pd.read_csv(data/'gwl_low_error5.csv').set_index('label')
allm=pd.read_csv(data/'model_all.csv')
assert a.models.eq(10).all() and b.models.eq(13).all() and len(w)==13
assert abs(a.loc['gwl_3','residual_depth100']-.06286934)<1e-7
assert abs(b.loc[('ssp585','calendar_2081'),'residual_depth100']-.29526691)<1e-7
labels=['gwl_1.5','gwl_2','gwl_3','gwl_4']
scens=['ssp126','ssp245','ssp585']
periods=['calendar_2021','calendar_2041','calendar_2061','calendar_2081']
pct=lambda v:f'{100*v:.1f}'
# Plot original available mass, recovered share and irrecoverable share together.
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':10,'pdf.fonttype':42})
fig,axs=plt.subplots(2,1,figsize=(6.1,6.9),gridspec_kw={'height_ratios':[1,1]},layout='constrained')
ax=axs[0]; x=np.arange(4); z=a.loc[labels]
res=z.residual_depth100.to_numpy()*100; rec=z.recovered_depth100.to_numpy()*100
ax.bar(x,rec,width=.58,color='#57A4A1',label='Recovered by searching to 100 m')
ax.bar(x,res,bottom=rec,width=.58,color='#C26048',label='Unmatched even to 100 m')
for i,l in enumerate(labels):
 vals=g[g.label==l].residual_depth100.to_numpy()*100
 jitter=np.linspace(-.14,.14,len(vals))
 ax.scatter(i+.40+jitter,vals,facecolors='white',edgecolors='#8B4936',linewidths=.7,s=15,zorder=3)
 if i>=2:
  ax.text(i,rec[i]/2,f'{z.loc[l,"conditional_recovery"]*100:.0f}%\nrecovered',ha='center',va='center',color='#143E3D',fontsize=9,fontweight='bold')
  ax.text(i,rec[i]+res[i]/2,f'{res[i]:.1f}',ha='center',va='center',color='white',fontweight='bold')
ax.set(xticks=x,xticklabels=['1.5*','2','3','4'],xlim=(-.55,3.75),ylim=(0,105),xlabel='Nominal global warming level (°C)',ylabel='Historical conditions (%)')
ax.set_title('a   Warming outpaces vertical recovery',loc='left',fontweight='bold')
ax.legend(loc='upper left',frameon=False,fontsize=8)
ax.text(.02,.75,'Open circles: model residuals',transform=ax.transAxes,fontsize=8,color='#8B4936')
ax=axs[1]; x=np.arange(4)
for s,col,name in zip(scens,['#347A84','#C78D30','#B3463E'],['SSP1-2.6','SSP2-4.5','SSP5-8.5']):
 v=b.loc[s].loc[periods].residual_depth100.to_numpy()*100
 cs=c[c.scenario==s]
 for _,m in cs.groupby('model'):
  ax.plot(x,m.set_index('label').loc[periods].residual_depth100*100,color=col,alpha=.10,lw=.7)
 ax.plot(x,v,color=col,marker='o',ms=4,lw=2,label=name)
 ax.annotate(f'{v[-1]:.1f}%',(3,v[-1]),xytext=(7,0),textcoords='offset points',color=col,va='center',fontweight='bold',fontsize=9)
ax.set(xticks=x,xticklabels=['2021–40','2041–60','2061–80','2081–2100'],xlim=(-.1,3.45),ylim=(0,105),ylabel='Unmatched even to 100 m (%)')
ax.set_title('b   Emissions shape residual exposure',loc='left',fontweight='bold')
ax.legend(loc='upper left',frameon=False,ncol=3,fontsize=8)
fig.savefig(root/'Figure5_warming.png',dpi=350);fig.savefig(root/'Figure5_warming.pdf');plt.close(fig)
# Scoped changes, retaining the base paragraph styles and other figures.
d=Document(sub/'mina_GCB_manuscript.docx')
original=list(d.paragraphs)
def setp(i,t):
 p=original[i];assert len(p.runs)==1,(i,len(p.runs));p.runs[0].text=t
def extend(i,t):setp(i,original[i].text+t)
def insert_after(i,t):
 p=original[i]; q=deepcopy(p._p);p._p.addnext(q)
 n=Paragraph(q,p._parent)
 assert len(n.runs)==1;n.runs[0].text=t;return n
def header(doc):
 for sec in doc.sections:
  for p in sec.header.paragraphs:
   for r in p.runs:r.text=r.text.replace('08r9','08r10')
p=original[4]
assert len(p.runs)==5
p.runs[0].text='Breeding penguins are tied to colonies but can follow changing ocean conditions by travelling farther or diving deeper. We asked how warming affects the value of vertical foraging flexibility. Near the Antarctic Peninsula, 99.9% of recovered temperature–salinity conditions reappeared exclusively deeper, on average 21 m below the former layer. Increasing observed Adélie ('
p.runs[2].text=') dive limits by 25% recovered more high-emissions-only losses than increasing radius (36.4% versus 8.2%). For tracked chinstrap ('
p.runs[4].text=') excursions, ten dives 25% deeper added an estimated 2.9 minutes, versus 154 minutes for a round trip 25% farther. In ten CMIP6 models reaching both 3°C and 4°C of global warming, the fraction of lost conditions recovered by searching to 100 m declined from 82% to 71%; residual loss rose from 6.3% to 16.4% of historical conditions. Across 13 models, late-century residual loss was 9.0%, 14.2% and 29.5% under low, moderate and high emissions, respectively. Central-place and optimal-diving theory explain why deeper search may provide a relatively low-time-cost response without redistribution of the breeding range, but its environmental benefits diminish relative to loss as warming increases. Future prey distributions and foraging returns remain untested.'
setp(12,'We compared gains from extending dive depth and foraging radius, distinguishing conditions lost only under high emissions from those lost in both scenarios. We asked how often penguins reach the relevant depths and feed there, compared recovery per additional time within tracked excursions, and tested the effect of spatial grain. Finally, we evaluated how the environmental opportunity for vertical compensation changes with global warming and emissions pathways.')
extend(15,' The extension to global warming levels and SSP1-2.6 was specified after the late-century analysis; we retained the original regional reference and matching criteria.')
insert_after(28,'To trace warming-dependent exposure, we reused those 38 tiles and native reference levels, all 13 climate models and the same fixed historical wet support and SD1 tolerance. We scored four 20-year windows from 2021–2040 to 2081–2100 under SSP1-2.6, SSP2-4.5 and SSP5-8.5. We also chose the first available 20-year window from 2015 onward reaching each nominal global warming level (1.5, 2, 3, 4°C above 1850–1900), comparing the same ten high-emissions models that reached all four. We report unmatched mass at the near-30-m reference layer, residuals when searching to 100 m, and recovery conditional on lost mass. Historical temperature and salinity were compared with World Ocean Atlas 2023 (WOA23) observed climatologies; alternative matching tolerances and a descriptive low-error-model subset test sensitivity (Supporting Information, section 17).')
setp(65,'Residual exposure increases with warming')
insert_after(70,'At the fixed near-30-m reference, loss increased from 35.0% at approximately 3°C to 56.1% at 4°C of global warming in ten common high-emissions models. Searching to 100 m recovered 82.0% and 70.8% of that loss, respectively; residual loss increased from 6.3% to 16.4% of all historical conditions (Fig. 5a). In the complete 13-model calendar comparison, late-century residual loss was 9.0%, 14.2% and 29.5% under SSP1-2.6, SSP2-4.5 and SSP5-8.5 (Fig. 5b). Residual loss increased from 3°C to 4°C under all four matching tolerances and in the five lower-error models selected by historical temperature and salinity fit; the absolute magnitude varied (Supporting Information, section 17).')
extend(73,' In the standardised near-30-m/100-km regional sensitivity, equal proportional changes in depth cap and radius sometimes favoured horizontal search instead (Supporting Information, section 17). The benefit of direction depends on the initial search geometry, rather than being an invariant property of depth.')
setp(78,'The warming trajectories reveal why a vertical buffer is not a substitute for mitigation. Between about 3°C and 4°C, searching deeper recovered a greater absolute share of historical water properties but a smaller fraction of the growing loss. A parent can therefore have more reason to search deeper while becoming less able to compensate for environmental change. This is a progressive constraint across the sampled warming levels, not a demonstrated biological threshold. Historical ocean-model errors and matching breadth alter the magnitude, and the trajectories do not predict prey responses. The residual loss under high emissions remains greater than under lower emissions, even when a 100-m search is allowed.')
extend(85,' The warming analysis uses NOAA NCEI World Ocean Atlas 2023 seasonal observed temperature and salinity climatologies (https://www.ncei.noaa.gov/products/world-ocean-atlas); exact-member source inventories, artifact hashes and derived model tables are indexed in the warming-level reproduction record.')
setp(133,'Data references: Tables S6–S7 and the CMIP6 bibliography list 321 store versions and 81 experiment references. The RAATD mirror (https://zenodo.org/records/3722948) identifies the original AADC DOI and extended contributor list; credit original contributors. Signy GPS/TDR data contain public sector information under Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Final source audit includes MAPPPD constituent records.')
header(d)
p=d.add_paragraph('Figure 5',style=original[143].style);p.paragraph_format.page_break_before=True
p=d.add_paragraph();p.alignment=1;p.add_run().add_picture(str(root/'Figure5_warming.png'),width=Inches(5.45))
p=d.add_paragraph('Warming-dependent vertical recovery and residual environmental exposure (38 Palmer-area tiles, 100-km search radius, SD1 tolerance, fixed historical native layer near 30 m). (a) Loss at that layer partitioned into conditions recovered by searching all native wet levels to 100 m (teal) and conditions still unmatched (rust); open circles show individual-model residuals, spaced horizontally for visibility. Percent labels within teal bars indicate recovery conditional on original loss. Same ten SSP5-8.5 models reaching all nominal levels. *Early-window overshoot: actual mean warming at 1.5°C is 1.73°C. (b) Equal-model means of residual loss to 100 m across all 13 models under each emissions scenario; thin lines show individual model trajectories. These are environmental matches, not measured dive limits, future prey or fitness.',style=original[145].style)
p.paragraph_format.keep_together=True
d.save(sub/'mina_GCB_manuscript.docx')
d=Document(sub/'mina_GCB_cover_letter.docx')
for i,t in {5:'Recovered conditions overwhelmingly reappeared deeper. Ten deeper dive cycles added about three minutes versus 154 minutes for a longer return trip. Vertical recovery declined from 82% to 71% of loss between 3°C and 4°C warming; residual loss increased from 9% to 30% across low to high late-century emissions.',7:'Breeding animals cannot simply relocate with climate. We identify a conditional vertical buffer and connect its warming-dependent limits to asymmetric movement costs and central-place foraging theory.'}.items():
 p=d.paragraphs[i];assert len(p.runs)==1;p.runs[0].text=t
header(d);d.save(sub/'mina_GCB_cover_letter.docx')
# A short, integrated SI extension rather than a new standalone supplement.
styles=getSampleStyleSheet()
styles['BodyText'].fontSize=9.5;styles['BodyText'].leading=13
styles['Heading2'].fontSize=12
story=[]
def para(t):story.append(RP(t,styles['BodyText']))
def title(t):story.append(RP(t,styles['Heading2']))
def tab(rows,widths):
 t=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E6EDF0')),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTNAME',(0,1),(-1,-1),'Helvetica'),('FONTSIZE',(0,0),(-1,-1),8.2),('BOTTOMPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),4),('ALIGN',(1,1),(-1,-1),'RIGHT'),('LINEBELOW',(0,0),(-1,0),.5,colors.grey),('LINEBELOW',(0,-1),(-1,-1),.5,colors.grey)]))
 story.extend([t,Spacer(1,9)])
title('17. Warming-dependent vertical recovery and historical model evaluation')
para('All 39 model–scenario combinations scored (13 models per SSP; 39,976 scored tile-method-window rows and 1,862 nominal warming-level non-attainment rows). The original 38-tile historical reference near 30 m, wet support, native-cell weights, monthly matches and surface-derived tolerances were retained. New scenarios and windows were required to contain the same finite data across the fixed historical candidate roster. Global mean annual near-surface air temperature was area- and days-weighted, relative to 1850–1900; the first complete 20-year window reaching each level was selected from starts 2015–2081. A level not reached is missing, not zero. The 3°C/4°C comparison uses the same ten SSP5-8.5 models; the four calendar windows use all 13 under each SSP.')
para('Table S17a. Mean modelled loss and recovery (%) using the original SD1 tolerance. Recovery is relative to conditions missing at the reference layer, not all conditions. The 1.5°C row is an early-window overshoot and has very little lost mass (one model with nonzero loss); do not infer a threshold from it.')
rows=[['Nominal °C','Actual °C','Loss','50 m residual','100 m residual','Recovered (%)']]
for l in labels:
 v=a.loc[l];rows.append([l[4:],f'{v.warming:.3f}',pct(v.baseline_loss),pct(v.residual_depth50),pct(v.residual_depth100),pct(v.conditional_recovery)])
tab(rows,[64,64,57,78,81,91])
para('Table S17b. Mean reference-layer loss and residual at 100 m in 2081–2100, all 13 models and all three SSPs.')
rows=[['SSP','Actual °C','Loss (%)','100 m residual (%)','Recovered (%)']]
for s in scens:
 v=b.loc[(s,'calendar_2081')];rows.append([s,f'{v.warming:.2f}',pct(v.baseline_loss),pct(v.residual_depth100),pct(v.conditional_recovery)])
tab(rows,[66,73,76,110,104])
para('Source integrity: original 37-case aggregate, GH Actions 51744476877, artifact 17834336290; exact-source low-emissions repairs for CanESM5 and CESM2-WACCM, run 51754374692, artifacts 17836207263 and 17836393788. The original members and reference geometry were retained. Direct ocean metadata repaired the CanESM5 consolidated index and static latitude bounds were parsed for CESM2-WACCM. Archive hashes and model-level tables are in the reproduction directory.')
story.append(PageBreak())
title('17 (continued). Sensitivity to matching breadth and directional geometry')
para('Table S17c. Residual loss (%) within 100 m and conditional recovery (%) in the same ten models at 3°C and 4°C, holding matching definitions fixed within each comparison. Absolute tolerance is 0.25°C and 0.1 practical salinity.')
rows=[['Tolerance','3°C residual','4°C residual','3°C recovery','4°C recovery']]
for method in ['SD0.5','SD1','SD2','absolute']:
 z=allm.query("method==@method and scenario=='ssp585' and model in @g.model.unique() and label in ['gwl_3','gwl_4']",engine='python').groupby('label').mean(numeric_only=True)
 vals=[z.loc['gwl_3'],z.loc['gwl_4']]
 rows.append([method,*[pct(v.residual_depth100) for v in vals],*[pct(v.recovered_depth100/v.baseline_loss) for v in vals]])
tab(rows,[85,85,85,85,85])
para('In the regional standardised geometry (baseline cap near 30 m, radius 100 km), 25% larger depth cap versus radius recovered 1.16 versus 4.12, 1.48 versus 3.90 and 2.37 versus 4.14 percentage points of all historical conditions in low, moderate and high late-century emissions. At 3°C the gains were 2.24 versus 4.06 points and at 4°C 2.91 versus 1.74 points. These geometric sensitivities do not reproduce individual foraging limits or time-normalised gains (Fig. 3).')
para('Historical ocean evaluation. WOA23 1-degree DJF observation means for 1995–2004 and 2005–2014 were matched to unique native model columns within the 37-tile observation-evaluation footprint (subset of the 38 projection tiles). At standard WOA depths within the upper 100 m, historical model values were interpolated only within wet levels, using observations with nonzero measured counts for both variables in both decades; observed in-situ temperatures were converted to potential temperature with TEOS-10. The two decades were averaged. Pooled RMSE weights depth aggregates by their model-cell counts. The 4747 model-cell–depth pairs are not independent observations; nearest WOA cells can repeat. This tests historical climatology, not small-scale predictive skill.')
para('Table S17d. Pooled historical temperature (°C) and practical salinity RMSE. A descriptive post-result sensitivity ranks all 13 by summed T/S RMSE ranks and selects the best five of the common ten, breaking ties by T. Models marked * were selected.')
rows=[['Model','T RMSE','S RMSE','Pairs']]
best={'MRI-ESM2-0','HadGEM3-GC31-LL','CanESM5-CanOE','CESM2','EC-Earth3'}
for v in w.itertuples():rows.append([v.model+('*' if v.model in best else ''),f'{v.T_RMSE:.3f}',f'{v.S_RMSE:.3f}',str(int(v.n))])
tab(rows,[200,75,75,75])
para('In this subset the 100-m residual was 0.04% at 3°C and 12.12% at 4°C. Magnitudes vary across models and tolerances; no bias correction was applied. Original results are retained.')
def footer(can,doc):
 can.setFont('Helvetica',8);can.setFillColor(colors.HexColor('#53616C'));can.drawString(49,28,'GCB-08r10 | Supporting Information, section 17');can.drawRightString(A4[0]-49,28,str(28+doc.page))
ext=rep/'warming_SI_extension.pdf'
SimpleDocTemplate(str(ext),pagesize=A4,leftMargin=49,rightMargin=49,topMargin=44,bottomMargin=47).build(story,onFirstPage=footer,onLaterPages=footer)
old=sub/'mina_GCB_supporting_information.pdf'; wr=PdfWriter()
for file in [old,ext]:wr.append(str(file))
temp=sub/'SI_tmp.pdf';wr.write(str(temp));temp.replace(old)
assert len(PdfReader(old).pages)==28+len(PdfReader(ext).pages)
manifest=json.loads((root/'SI_MANIFEST.json').read_text())
manifest['reviewer_pages']=len(PdfReader(old).pages)
manifest['changes'].append('r10: integrated warming-dependent recovery, full 13-model calendar comparisons, WOA23 and tolerance/geometry sensitivities; new Figure 5.')
(root/'SI_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
