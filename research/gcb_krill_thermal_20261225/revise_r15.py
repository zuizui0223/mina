from pathlib import Path
from docx import Document
from docx.shared import Inches
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
import sys, json, re, fitz, pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(sys.argv[1]); sub=root/'submission'; rep=root/'reproduction'/'editorial_r15'; rep.mkdir(parents=True,exist_ok=False)
d=Document(sub/'mina_GCB_manuscript.docx'); p=d.paragraphs
assert p[0].text.startswith('Ocean warming reorganises') and '1.50°C' in p[60].text
def one(i,t):
    assert len(p[i].runs)==1,(i,len(p[i].runs))
    p[i].runs[0].text=t
def replace(i,a,b):
    rr=[r for r in p[i].runs if a in r.text];assert len(rr)==1,(i,a)
    rr[0].text=rr[0].text.replace(a,b)
def version(doc):
    for sec in doc.sections:
        for par in sec.header.paragraphs:
            for r in par.runs:r.text=r.text.replace('08r14.4','08r15')
replace(4,'Climate tracking is usually viewed as a geographical response to environmental change. For marine predators returning to a breeding colony, however, ocean warming can reorganise the water column within an existing foraging range.','For breeding marine predators, tracking a changing ocean need not involve a shift in breeding range: parents can also change how deeply they forage.')
replace(4,'Present-day krill and feeding depths overlapped projected recovery depths, although a short survey found no evidence that krill swarms tracked matching water.','Projected recovery depths overlapped observed krill swarms and camera-recorded prey captures. The temperature component of krill growth declined less at 45 than at 30 m under high emissions, although swarm depths showed no detectable tracking of matching water in a short survey.')
replace(4,'These findings show that the spatial direction and persistence of changing water conditions determine the opportunities for behavioural compensation. For breeding predators, climate tracking may involve changing dives rather than relocating breeding ranges, with benefits contingent on prey distributions.','Ocean warming thus changes the value of behavioural flexibility through the three-dimensional configuration of foraging environments. The persistence of accessible conditions and the response of prey determine how much deeper diving could compensate for climate change.')
replace(7,'The ecological consequences of warming therefore depend not only on the displacement of environmental conditions but on the direction in which animals can track them.','The ecological consequences of warming therefore depend not only on how far environmental conditions move, but on the direction in which a parent can follow them. Recent risk assessments emphasise breeding constraints in marine predators (Sojitra et al., 2024); the vertical dimension offers a distinct way to examine these constraints.')
replace(10,'These associations vary among prey and life stages. We use coincident temperature and salinity to describe familiar water without assuming that a match predicts feeding success.','Predator and prey distributions may respond differently to climate change, altering their spatial overlap (Bas et al., 2025). In diving predators, this raises a further question: whether water conditions and prey remain together in layers that parents can reach. We use coincident temperature and salinity to describe familiar water and prey observations to examine this ecological setting.')
one(11,'Behavioural flexibility is valuable when environmental alternatives remain within reach. Deeper diving could allow a parent to encounter familiar water without abandoning an established horizontal patch, whereas the disappearance of these conditions from the accessible water column leaves fewer options. The extent to which either adjustment matters will depend on the breadth of conditions used by predators and prey. This makes the spatial configuration of changing water a component of climate exposure, alongside the magnitude of change itself.')
one(12,'We examined this idea in breeding penguins by asking three linked questions: where familiar water conditions reappear and how their persistence changes with warming; how much vertical versus horizontal search can recover within observed movement limits and time budgets; and how projected recovery depths relate to prey and feeding depths. We combined regional climate projections, paired excursion records, acoustic surveys, published prey physiology and animal-borne video to link changes in the ocean to the daily foraging decisions of breeding predators.')
one(59,'Deeper water overlaps observed feeding and offers relative thermal refuge for krill')
replace(60,'(Fig. 4c).','(SI section 12).')
replace(60,'The projected thermal growth component nevertheless favoured 45 over 30 m','The projected thermal growth component favoured 45 over 30 m')
replace(60,'(−0.058 at 30 m; −0.026 at 45 m; mm per day).','(−0.058 at 30 m; −0.026 at 45 m; mm per day; Fig. 4c).')
replace(61,'28 of 34 chinstraps entering the band made apparent captures there on multiple dives; 45.5% of captures occurred on dives reaching at least 50 m.','28 of 34 chinstraps entering the band made apparent captures there on multiple dives (Fig. 4d); 45.5% of apparent captures within the band occurred on dives reaching at least 50 m.')
one(64,'Ocean warming can alter where breeding predators forage without moving their colonies. Nearly all historical temperature–salinity combinations that reappeared at another depth along the Antarctic Peninsula were found deeper, and the predominance of downward recovery persisted under equal adjacent-layer search opportunity. Cooler and saltier water below the future reference layer retained familiar combinations. Climate tracking therefore has a vertical dimension: parents could change their dives rather than abandon established horizontal foraging patches. Our results connect this environmental reorganisation with the time budgets and feeding depths of breeding penguins.')
one(65,'The ecological value of this vertical option depends on how warming redistributes water. At observed regional search limits, deeper diving recovered more conditions lost only under high emissions than comparable radial expansion. When both scenarios lost the same conditions, either adjustment recovered little. Standardised starting limits sometimes favoured horizontal search (SI section 17), illustrating why the direction of environmental displacement must be considered relative to the range an animal already uses. Behavioural flexibility has different value depending on what remains accessible.')
one(66,'Central-place foraging and optimal-diving theory explain why vertical and horizontal search are not equivalent. Parents commute once per return trip but pay descent, ascent and recovery costs on each dive. Yet estimated extra time for deeper dives at Signy was much smaller than for extending the journey, even when all qualifying dives were deepened. Independent Palmer excursions showed a similar asymmetry. The paired local comparisons connect that time budget to environmental recovery within the same excursion. When alternatives remain nearby but deeper, a parent can potentially reach them without the substantial time spent travelling farther; when alternatives disappear, even inexpensive search achieves little.')
one(67,'This relationship creates scope for ecological differences among individuals, seasons and species. Predators with broader environmental use may not need to change their movements, whereas animals using a narrow range may benefit from adjusting dive depth where those conditions persist. At Palmer, gentoo penguins used broader breeding schedules and foraging depths than Adélie penguins (Cimino et al., 2026). Likewise the wider environmental tolerance left most Signy excursions with no initial loss, whereas narrower definitions generated greater recovery opportunities. These patterns motivate comparisons of ecological breadth and behavioural flexibility without assigning species-specific vulnerability from these excursion samples.')
one(68,'The scale of the environment that animals experience also matters. Coarsening the same ocean fields reduced the accessible horizontal columns and altered estimated losses and recovery. Coarse fields reveal broad changes around colonies, whereas finer fields better resolve the alternatives within individual foraging excursions. Thus the spatial grain of environmental estimates can alter the inferred value of behavioural flexibility even within one climate model and forcing pathway.')
one(69,'The overlap with actual feeding depths gives the vertical mechanism ecological meaning. Acoustic krill detections at Palmer, repeated dives at Signy and camera-recorded apparent captures at Monroe and Powell each overlapped the 40 to <50 m recovery band. Nearly half of apparent captures within that band occurred during dives reaching at least 50 m, showing why dive maxima alone do not describe the depth of feeding. The projected temperature component of krill growth also declined less at 45 than at 30 m: under high emissions, 45 m water approached the temperature of 30 m water under low emissions. A deeper layer can therefore represent relative thermal refuge even as conditions deteriorate at both depths.')
one(70,'The intriguing question is whether prey will move with the water or redistribute independently. In the short Palmer survey, swarm centres did not detectably follow the depth of matching water. Food supply, stratification and behaviour may shape where krill congregate, so a layer retaining favourable physical conditions need not contain profitable prey. This is a vertical counterpart to the potential geographical predator–prey mismatches projected by Bas et al. (2025). Simultaneous depth-resolved observations would test how this overlap changes with warming. Our separate-site evidence concerns accessible water and observed feeding depth, rather than realised future prey distributions, net energetic gains or optimal behaviour; the mixed-layer test also did not resolve a short-term dive-depth response (SI section 10).')
# Keep observational caveat and regional model comparison in one paragraph rather than repeating.
one(71,'Regional hydrography determines the direction of these changes. Southern Ocean satellite observations show an increase in surface salinity south of 50°S since 2015 following decades of freshening (Silvano et al., 2025), highlighting the roles of sea ice, mixing, freshwater and circulation. Our projected deepening is not an observed local trend: WOA23 evaluates historical climatological agreement, and depth-resolved observations near colonies would connect changing temperature–salinity structure with local processes.')
one(72,'The ability to compensate through deeper search decreases as warming removes familiar conditions from the accessible water column. Across the 13 models, even searching to 100 m left 29.5% unmatched under high emissions compared with 9.0% under low emissions. Responses differed among models rather than indicating a common threshold; warming level alone did not uniquely determine local exposure (SI section 18). Emissions mitigation retains environmental opportunities, while behavioural flexibility influences which remaining opportunities parents can reach. Krill fisheries introduce another dimension: overlap between fishing and predator foraging areas and depths is already documented in the Scotia Sea and South Orkney Islands (Hinke et al., 2017; Warwick-Evans et al., 2018). Changing prey depth may alter that overlap and the effort required to provision chicks. Monitoring krill and predator feeding depths alongside catches would help ecosystem-based management account for a changing water column.')
one(73,'These results lead to a testable prediction: when prey remain within displaced layers, parents may maintain familiar horizontal patches while adjusting dive depths and underwater residence time; when profitable layers exceed diving capacity, parents may travel farther or provision chicks less frequently. Marginal-value reasoning predicts responses to changing travel time (Charnov, 1976), with oxygen and surface-recovery constraints limiting additional feeding time (Houston & Carbone, 1992). Joint measurements of prey depth, diving and chick provisioning can distinguish these alternatives. More broadly, climate tracking in central-place marine predators is a three-dimensional ecological process whose possibilities change as warming reshapes the foraging environment.')
# Rebuild Fig 4 using archived displayed values for unchanged a/b, model scores and observed counts for c/d.
oldpic=d.part.rels['rId17'].target_part.blob;(rep/'Figure4_r14.4.png').write_bytes(oldpic)
a=pd.read_csv(root/'reproduction/krill_thermal_absolute/model_scores.csv').query("target==45 and label=='calendar_2081'")
assert len(a)==39 and (a.groupby('scenario').size()==13).all()
m=a.groupby('scenario')[['abs30','absdeep']].mean().loc[['ssp126','ssp245','ssp585']]
assert np.allclose(m.loc['ssp585'],[-.057865,-.025670],atol=1e-6)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10.3,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':10.3,'axes.titlesize':11.3,'axes.titleweight':'bold','axes.axisbelow':True})
fig=plt.figure(figsize=(7.05,7.1),layout='constrained')
gs=fig.add_gridspec(2,2,height_ratios=[1,1.03]); ax=fig.add_subplot(gs[0,0]); bx=fig.add_subplot(gs[0,1],sharey=ax)
bands=['0–10','10–20','20–30','30–40','40–50','50–60','60–70','70–80']; y=np.arange(8)
for z,title,vals,c in [(ax,'a  Projected recovery',[0,0,.2,17,36.7,26.8,17.5,1.8],'#16647b'),(bx,'b  Observed krill swarms',[10.3,17.4,27.6,19.7,16.6],'#b65a23')]:
 z.axhspan(3.55,4.45,color='#ffedbc',zorder=0);z.barh(y[:len(vals)],vals,height=.65,color=c)
 for j,v in enumerate(vals):z.text(v+.7,j,f'{v:.1f}',va='center',fontsize=9)
 z.set(yticks=y,yticklabels=bands,xlim=(0,45),ylim=(7.55,-.5));z.grid(axis='x',alpha=.22);z.set_title(title,loc='left')
ax.set_ylabel('Depth (m)');ax.set_xlabel('Recovered combinations (%)');bx.set_xlabel('Daily share of detections (%)')
bx.axhspan(4.5,7.5,color='#edf0f1',zorder=0);bx.text(22,6,'Uneven coverage\n3 of 12 days had\nrecords at ≥50 m',ha='center',va='center',fontsize=9)
cx=fig.add_subplot(gs[1,0]);dx=fig.add_subplot(gs[1,1])
x=np.arange(3);cx.axhline(0,color='#888',lw=.8);cx.bar(x-.17,m.abs30,.32,color='#b65a23',label='30 m');cx.bar(x+.17,m.absdeep,.32,color='#16647b',label='45 m');cx.set_xticks(x,['Low','Medium','High']);cx.set_ylabel('Change in thermal component (mm/day)');cx.set_title('c  Krill thermal response',loc='left');cx.set_ylim(-.068,.012);cx.legend(frameon=False,loc='lower left',fontsize=9);cx.grid(axis='y',alpha=.2);cx.text(.02,.98,'2081–2100 vs historical',va='top',transform=cx.transAxes,fontsize=9)
dx.set_title('d  Repeated use of 40–50 m',loc='left',fontsize=10.6);dx.set_xlim(0,100);dx.set_ylim(-.25,2.15);dx.barh([1.45,.40],[100,100],height=.32,color='#e6edef');dx.barh([1.45,.40],[111/150*100,28/34*100],height=.32,color=['#187565','#405e89']);dx.text(0,1.78,'Signy · repeated dives',fontsize=9.5);dx.text(0,.73,'Monroe/Powell · repeated captures',fontsize=9.5);dx.text(111/150*100-3,1.45,'111/150',color='white',va='center',ha='right',fontsize=9,fontweight='bold');dx.text(28/34*100-3,.40,'28/34',color='white',va='center',ha='right',fontsize=9,fontweight='bold');dx.set_xlabel('Share of deployments or birds (%)');dx.set_yticks([]);dx.spines['left'].set_visible(False);dx.grid(axis='x',alpha=.2);dx.text(0,1.18,'≥10 dive maxima',fontsize=8.5);dx.text(0,.13,'≥2 dives with apparent captures',fontsize=8.5)
fig.savefig(root/'Figure4_ecological.png',dpi=350);fig.savefig(root/'Figure4_ecological.pdf');plt.close(fig)
p[147].runs[0]._r.remove(p[147].runs[0]._r.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}drawing'))
p[147].runs[0].add_picture(str(root/'Figure4_ecological.png'),width=Inches(5.75))
one(148,'(a) Nearest projected recovery depths near Palmer Deep Canyon (24 tiles, SSP5-8.5, January–February 2081–2100). (b) Mean daily acoustic swarm detections over 12 survey days in 2020; deeper coverage was uneven. Shading identifies 40 to <50 m. (c) Model-equal mean changes in the temperature component of krill growth from 1995–2014 to 2081–2100 (13 models, 38 tiles), at fixed food and body size (SI section 20). (d) Signy deployments with at least ten dive maxima in the band and Monroe/Powell chinstraps entering the band with apparent captures on at least two dives. The two observations describe different sites, periods and denominators; neither estimates future prey availability.')
# Add two directly relevant, verified publications, alphabetically.
def before(par,text):
 new=OxmlElement('w:p');par._p.addprevious(new);np=Paragraph(new,par._parent);np.style=par.style;np.add_run(text)
before(p[86],'Bas, M., Ouled-Cheikh, J., Fuster-Alonso, A., Julià, L., March, D., Ramírez, F., Cardona, L., & Coll, M. (2025). Potential spatial mismatches between marine predators and their prey in the Southern Hemisphere in response to climate change. Global Change Biology, 31, e70080. https://doi.org/10.1111/gcb.70080')
target=next(q for q in p if q.text.startswith('Statscewich,'))
before(target,'Sojitra, M., Corney, S., Hemer, M., Hamilton, S., McInnes, J., Thalmann, S., & Lea, M.-A. (2024). Traversing the land-sea interface: A climate change risk assessment of terrestrially breeding marine predators. Global Change Biology, 30, e17452. https://doi.org/10.1111/gcb.17452')
version(d);d.save(sub/'mina_GCB_manuscript.docx')
c=Document(sub/'mina_GCB_cover_letter.docx');version(c)
for q in c.paragraphs:
 if q.text.startswith('Familiar water conditions predominantly'):
  q.runs[0].text='Familiar water conditions predominantly reappear deeper. Diving deeper adds much less time than travelling farther; recovery depths overlap observed prey and feeding depths. A deeper layer retains a relative thermal advantage for krill, but stronger emissions deplete even deeper environmental alternatives.'
 if q.text.startswith('We link multi-model'):
  q.runs[0].text='We link 13-model projections, observed foraging movements, prey physiology and feeding records to a general ecological question: how warming changes the value of behavioural flexibility in animals constrained by their breeding locations.'
c.save(sub/'mina_GCB_cover_letter.docx')
# SI retains all evidence; only header/version and old panel-c pointer change.
f=sub/'mina_GCB_supporting_information.pdf';pdf=fitz.open(f);assert len(pdf)==34
for pg in pdf:
 changes=[]
 for b in pg.get_text('dict')['blocks']:
  for l in b.get('lines',[]):
   for s in l['spans']:
    t=s['text'];new=t.replace('GCB-08r14.4','GCB-08r15')
    if pg.number==19:new=new.replace('Fig. 4c','arch.')
    if t!=new:
     changes.append((s,new));rect=fitz.Rect(s['bbox'])
     if t=='Fig. 4c':rect.x1=447.0
     pg.add_redact_annot(rect,fill=(1,1,1))
 if changes:
  pg.apply_redactions(images=0,graphics=0,text=0)
  for s,new in changes:
   col=s['color'];pg.insert_text(s['origin'],new,fontname='hebo' if s['flags']&16 else 'helv',fontsize=s['size'],color=tuple(((col>>sh)&255)/255 for sh in (16,8,0)))
tmp=sub/'si_tmp.pdf';pdf.save(tmp,garbage=3,deflate=True);pdf.close();tmp.replace(f)
j=json.loads((root/'SI_MANIFEST.json').read_text());j['changes'].append('r15: ecology-first text and Figure 4; original panel c retained in reproduction/editorial_r15/Figure4_r14.4.png; all SI analyses retained.');(root/'SI_MANIFEST.json').write_text(json.dumps(j,indent=2)+'\n')
print('Abstract words:',len(d.paragraphs[4].text.split()),'SI pages:',len(fitz.open(f)))
