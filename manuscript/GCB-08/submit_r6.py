from pathlib import Path
import re, json
from copy import deepcopy
from docx import Document
from docx.shared import Inches, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

root=Path('.')
main=root/'mina_GCB_manuscript.docx'
d=Document(main)
p=d.paragraphs
assert len(p)==173 and p[0].text.startswith('Vertical foraging')
def replace(q, value):
    if q.runs:
        q.runs[0].text=value
        for r in q.runs[1:]: r.text=''
    else: q.add_run(value)
def drop(q):
    q._p.getparent().remove(q._p)
def before(q,text,style='Normal'):
    return q.insert_paragraph_before(text,style=style)
def revise_header(doc):
    for sec in doc.sections:
        for para in sec.header.paragraphs:
            if '08r' in para.text:
                replace(para,re.sub(r'08r[345]', '08r6',para.text).replace('20 DEC 2026','22 DEC 2026'))
def rename_refs(s):
    # Simultaneous substitution: retained original maps become Fig. 4;
    # original directional panels become Fig. 1; former figures 3–6 become E1–E4.
    s=re.sub(r'\b(Fig(?:ure)?s?\.?\s+)([1-6])([a-g]?)(?![0-9])',
        lambda m: m[1]+({'1':'4','2':'2' if m[3] in 'defg' and m[3] else '1','3':'E1','4':'E2','5':'E3','6':'E4'}[m[2]])+m[3],s)
    return s
# Preserve all original displaced figures and surface context, using the source DOCX
# so relationships and figure pixels survive without lossy copy or re-render.
e=Document(main); ep=e.paragraphs
keep={0,50,51,52,81,82,83,*range(161,173)}
for i,q in enumerate(ep):
    if i not in keep: drop(q)
replace(ep[0],'Supporting figures E1–E4 and Antarctic surface context')
for i in [82,83,163,166,169,172]:
    replace(ep[i],rename_refs(ep[i].text))
for i,n in [(161,1),(164,2),(167,3),(170,4)]: replace(ep[i],f'Figure E{n}')
revise_header(e)
e.save('mina_GCB_extended_figures.docx')
# Main title page
before(p[1],'Running title: Vertical foraging buffers penguin exposure')
replace(p[1],'Authors: [full names and agreed order] • Affiliations: [all affiliations] • Corresponding author: [name, postal address, email, telephone] • Submitting author ORCID: [ORCID]')
replace(p[3],'Breeding penguins must return to a colony to provision offspring, but can search farther away or deeper in the water column. We asked whether vertical flexibility could preserve access to familiar temperature–salinity conditions under climate change. Near the Antarctic Peninsula, 99.9% of the conditions recovered at another depth reappeared exclusively deeper, on average about 21 m below the former layer. Across the regional model ensemble, increasing observed Adélie dive limits by 25% (11 deployments) recovered more conditions lost only under high emissions than increasing radius by 25% (36.4% versus 8.2%). In 23 chinstrap excursions, estimated median additional time was 2.9 min for ten dives 25% deeper and 154 min for a round trip 25% farther. Native-grid comparisons showed that the opportunity for compensation depends on environmental matching tolerance and spatial grain. Yet a 100-m search under high emissions left more regional conditions unmatched than present-day dive limits under moderate emissions (17.7% versus 13.5%). These asymmetric time costs link central-place foraging and climate exposure: diving deeper could partly buffer environmental displacement without moving the breeding site. Whether prey will occupy the newly accessible layers remains unknown.')
replace(p[4],p[4].text+', behavioural flexibility, optimal diving')
# Insert scientific name after first common name, preserving italics.
def taxon(q, name, sci):
    old=q.text
    m=re.search(r'\b'+re.escape(name)+r'\b',old,re.I)
    assert m,(name,old)
    replace(q,old[:m.end()]+' (')
    q.add_run(sci).italic=True
    q.add_run(')'+old[m.end():])
# Both first abstract occurrences occur in the same paragraph; split once.
old=p[3].text
parts=re.split(r'(Adélie|chinstrap)',old,maxsplit=2)
assert len(parts)==5
replace(p[3],parts[0]+parts[1]+' (')
p[3].add_run('Pygoscelis adeliae').italic=True
p[3].add_run(')'+parts[2]+parts[3]+' (')
p[3].add_run('Pygoscelis antarcticus').italic=True
p[3].add_run(')'+parts[4])
taxon(p[24],'gentoo','Pygoscelis papua')
# Introduce krill species only where specifically Antarctic krill is named.
taxon(p[9],'Antarctic krill','Euphausia superba')
# Main cross-references. Do not rewrite references/source bibliography.
for i in range(5,109):
    if i in [9,24]: continue
    q=p[i]; new=rename_refs(q.text)
    if new!=q.text: replace(q,new)
# Focus main on directional recovery, feeding evidence, cost, and residual loss.
# Methods for wide surface context remain in extended SI; keep their citation in main.
replace(p[53],'Supporting information documents native-depth controls, regional and biological sensitivity analyses, source inventories and the Antarctic surface context (Supporting Figures E1–E4). The local time-budget and spatial-grain analyses are detailed in Biology Supplement sections 15–16.')
for i in [50,51,52,81,82,83]: drop(p[i])
# Reduce subheadings without deleting methods/results.
for i in [27,33,40,46,48,74,76,79]: drop(p[i])
replace(p[55],'Residual exposure under higher emissions')
replace(p[61],'Familiar conditions reappear below the original layer')
replace(p[64],'Observed feeding depths overlap projected recovery depths')
replace(p[69],'Depth and distance offer unequal opportunities and time costs')
# Move regional scenario risk to end of Results (retains all values and checks).
for i in range(55,61):
    p[84]._p.addprevious(p[i]._p)
# Explicit labels in results.
replace(p[71],p[71].text+' The regional recovery comparison uses the 11 Adélie deployments meeting the paired-record quality checks (Fig. 3a).')
replace(p[77],p[77].text.replace('ten deeper dive cycles','ten dive cycles 25% deeper').replace('extended round trip','round trip 25% farther')+' Extending all qualifying dive cycles by 25% had a median estimated cost of 32.5 min (Fig. 3b).')
replace(p[78],p[78].text+' Figure 3c shows the unconditional paired contrast under the primary and narrow tolerance.')
replace(p[80],p[80].text+' The decline in five-column support is shown in Fig. 4b.')
# Main discussion keeps ecological limits; relocate ancillary details to SI.
e.add_heading('Additional interpretation and sensitivity analyses',level=1)
for i in [87,89,93,94,96]:
    e.add_paragraph(p[i].text)
    drop(p[i])
e.save('mina_GCB_extended_figures.docx')
# Cleaner availability paragraph, retain full original technical provenance in separate note
availability=[p[i].text for i in range(100,105)]
Path('REPRODUCTION_AND_DEPOSIT.md').write_text('# Reproduction details retained from r5\n\n'+'\n\n'.join(availability)+'\n\n## Deposit decision before publication\n- Confirm redistribution rights for each source; link original third-party datasets rather than re-upload where not permitted.\n- Archive author-generated code, permitted derived data, environment/dependencies, checksums, and source inventory in a persistent repository after author approval.\n- Confirm code licence and DOI; do not claim an unissued identifier.\n',encoding='utf-8')
replace(p[100],'The climate and biological source datasets are cited in the References and Tables S6–S7. Analysis code, derived summaries and source inventories are maintained at https://github.com/zuizui0223/mina. A persistent data and code deposit is planned; the final DOI and redistribution permissions require author confirmation.')
replace(p[101],'Published video annotations and depth records are available from the source repository associated with Oosthuizen et al. (2025; revision 54d3372). Palmer observations are available through BCO-DMO datasets 949922 and 916046 (CC BY 4.0).')
replace(p[102],'GLORYS12V1 mixed-layer thickness is available through NCAR GDEX (https://doi.org/10.5065/3NSD-QP06). Native CESM-HR fields are available through GDEX datasets d651007, d651043 and d651009 (Castruccio et al., 2024a, 2024b, 2025).')
replace(p[103],'The accompanying reproduction record identifies exact archived inputs, verification runs and known replay limits, including the released BAS GPS archive and the archived surface rank summary.')
drop(p[104])
# Figures: retain original Fig. 2 direction/biological images; create quantitative headline figure.
for i,new in [(155,'Figure 1'),(158,'Figure 2'),(152,'Figure 4 (continued): regional geography')]: replace(p[i],new)
# Fig. 2 panels d–g are original panel labels, explicitly identified in caption.
# Figure 3: three distinct evidence panels, no pooling of species or scales.
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
green='#167d78'; orange='#b87432'
fig,axs=plt.subplots(3,1,figsize=(6.2,7.2),layout='constrained')
ax=axs[0]; vals=[36.4,8.2]
ax.barh([1,0],vals,color=[green,orange],height=.53); ax.set_yticks([1,0],['Depth +25%','Radius +25%']); ax.set_xlim(0,48)
for y,v in zip([1,0],vals): ax.text(v+.7,y,f'{v:.1f}%',va='center')
ax.set_xlabel('High-only loss recovered (%)');ax.set_title('a  Regional opportunity | 13 models, 11 Adélie deployments',loc='left',fontsize=10)
ax=axs[1]; vals=[2.9,32.48,154]
ax.barh([2,1,0],vals,color=[green,green,orange],height=.55);ax.set_yticks([2,1,0],['10 deeper cycles','All qualifying cycles','Longer round trip']); ax.set_xlim(0,185)
for y,v in zip([2,1,0],vals): ax.text(v+2,y,f'{v:.1f}',va='center')
ax.set_xlabel('Median extra time (min)');ax.set_title('b  Local time budgets | 23 chinstrap excursions',loc='left',fontsize=10)
ax=axs[2]; ax.axvline(0,color='0.55',lw=1);ax.scatter([0,116.5],[1,0],c=[green,green],zorder=3)
ax.errorbar(116.5,0,xerr=[[116.5-66.1],[152-116.5]],fmt='none',color=green,capsize=4)
ax.set_yticks([1,0],['Primary q90','Half q90']);ax.set_xlim(-15,175);ax.set_ylim(-.5,1.5);ax.text(4,1,'0; 17/19 without loss',va='center',fontsize=9);ax.text(116.5,.22,'116.5',ha='center',fontsize=9)
ax.set_title('c  Same-trip efficiency | 19 native-grid excursions',loc='left',fontsize=10)
ax.set_xlabel('Depth minus radius (percentage points of all references / extra h)')
fig.savefig('Figure3_directional_cost.png',dpi=300);plt.close(fig)
fig,axs=plt.subplots(2,1,figsize=(6.2,4.8),layout='constrained')
ax=axs[0]; vals=[13.5,35.7,17.7]; ax.barh([2,1,0],vals,color=['#6c98ae','#bb7941','#bb7941'],height=.55)
ax.set_yticks([2,1,0],['Moderate, observed limits','High, observed limits','High, 100 m search']);ax.set_xlim(0,45)
for y,v in zip([2,1,0],vals):ax.text(v+.7,y,f'{v:.1f}%',va='center')
ax.set_xlabel('Historical combinations unmatched (%)');ax.set_title('a  Regional exposure | 90 tiles, common Adélie limits',loc='left',fontsize=10)
ax=axs[1]; x=np.arange(4);ax.plot(x,[19,6,1,0],color=green,marker='o',label='Origin A');ax.plot(x,[19,3,1,0],color=orange,marker='s',ls='--',label='Origin B')
ax.set_xticks(x,['Native','0.25°','0.5°','1°']);ax.set_yticks([0,5,10,15,20]);ax.set_ylim(-.5,21)
ax.set_ylabel('Excursions with ≥5 columns');ax.set_title('b  Same-model spatial support | 23 excursions',loc='left',fontsize=10);ax.legend(frameon=False,loc='upper right')
fig.savefig('Figure4_exposure_grain.png',dpi=300);plt.close(fig)
# Existing figure blocks keep image relationships; new plots inserted before maps.
for i in range(161,173): drop(p[i])
# Move original map block after retained depth and biology blocks.
for i in [152,153,154]:
    d._body._body.insert(len(d._body._body)-1,p[i]._p)
def insert_plot(anchor,title,file,caption):
    h=before(anchor,title,'Heading 2');h.paragraph_format.page_break_before=True
    q=anchor.insert_paragraph_before();q.alignment=WD_ALIGN_PARAGRAPH.CENTER;q.add_run().add_picture(file,width=Inches(5.35 if title=='Figure 3' else 5.9))
    c=before(anchor,caption);c.paragraph_format.line_spacing=1.1
insert_plot(p[152],'Figure 3','Figure3_directional_cost.png','(a) Regional 13-model comparison using 11 Adélie paired deployments: conditional recovery among references missing only under SSP5-8.5. (b) Estimated median time added by 25% deeper dives or 25% greater radius on the same 23 Signy chinstrap excursions; all qualifying cycles are a sensitivity. These two panels describe different samples and are not divided by one another. (c) Native CESM-HR RCP sensitivity: unconditional paired depth-minus-radius efficiency (deployment-weighted median, percentage points of all historical references per added hour) at five-column support. At primary tolerance 17/19 excursions lacked high-only losses, so the median was zero; narrow tolerance 95% season-stratified interval shown. Time is not energy or measured foraging return.')
insert_plot(p[152],'Figure 4','Figure4_exposure_grain.png','(a) Equal-model regional historical reference mass unmatched at 90 tiles using a common observed Adélie benchmark (47 deployments) or hypothetical 100 m search. (b) Number of the same 23 Signy chinstrap excursions meeting five-column support after aggregation of the same CESM-HR fields at two bin origins. Curves coincide at native grain, 0.5° and 1°. Panel (b) describes representation, not additional climate simulations.')
# References figure 1 and 2 preserve original panel text.
p[155].paragraph_format.page_break_before=True
p[158].paragraph_format.page_break_before=True
p[152].paragraph_format.page_break_before=True
# Main review formatting; figure captions use normal 1.1 to preserve readability.
for q in d.paragraphs:
    if not q._p.xpath('.//w:drawing'):
        q.paragraph_format.line_spacing=2.0
for q in d.paragraphs:
    if q in [p[157],p[160],p[154]] or q.text.startswith('(a) Regional 13-model') or q.text.startswith('(a) Equal-model regional'):
        q.paragraph_format.line_spacing=1.1
for q in [p[157],p[160],p[154],p[155],p[158],p[152]]:
    q.paragraph_format.line_spacing=1.05
p[2].paragraph_format.page_break_before=True
p[5].paragraph_format.page_break_before=True
for sec in d.sections:
    sect=sec._sectPr
    for el in sect.findall(qn('w:lnNumType')): sect.remove(el)
    el=OxmlElement('w:lnNumType');el.set(qn('w:countBy'),'1');el.set(qn('w:restart'),'continuous');el.set(qn('w:distance'),'240')
    sect.insert_element_before(el,'w:pgNumType','w:cols','w:formProt','w:vAlign','w:docGrid')
revise_header(d)
d.save(main)
assert len(p[3].text.split())<=300
# Update SI references; keep numbered sections aligned with manuscript.
for fn in ['mina_GCB_biology.docx','mina_GCB_regional_appendix.docx']:
    s=Document(fn)
    for q in s.paragraphs:
        old=q.text
        if fn.endswith('regional_appendix.docx'):
            # Explicit main vs appendix references only.
            new=re.sub(r'(?i)(main Fig(?:ure)?\.?\s*)([1-6])',lambda m:m[1]+{'1':'4','2':'1','3':'E1','4':'E2','5':'E3','6':'E4'}[m[2]],old)
            if old.startswith('Original figures 2, 3, 4'):
                new='Original figures 2, 3, 4 and 6 appear as supporting Figures E3, E4 and main Figures 1–2 and 4, respectively. Appendix figure numbering is retained.'
        else:
            new=re.sub(r'(?i)(main Fig(?:ure)?\.?\s*)([1-6])',lambda m:m[1]+{'1':'4','2':'1','3':'E1','4':'E2','5':'E3','6':'E4'}[m[2]],old)
            if old.startswith('10   Signy results'): new=old.replace('10   ','',1);q.style='Heading 2'
        new=re.sub(r'(?i)main (Fig(?:ure)?\.?\s*)E([1-4])',r'Supporting \1E\2',new)
        new=re.sub(r'(?i)main (Fig(?:ure)?\.?\s*)1([d-g])',r'main \g<1>2\2',new)
        if new!=old: replace(q,new)
    if fn.endswith('regional_appendix.docx'):
        for sh in s.inline_shapes:
            sh.width=int(sh.width*.88)
            sh.height=int(sh.height*.88)
    revise_header(s);s.save(fn)
# GCB checklist: seven items; first five responses each <=50 words.
cover=Document('mina_GCB_cover_letter.docx')
for q in cover.paragraphs[1:]: drop(q)
replace(cover.paragraphs[0],'Global Change Biology | Research Article')
cover.add_paragraph(d.paragraphs[0].text)
qs=[
('1. Scientific question','When familiar ocean conditions shift under climate change, can colony-bound marine predators preserve environmental access by diving deeper rather than travelling farther, and how do the costs of those alternatives differ?'),
('2. Key findings','Recovered conditions predominantly reappeared deeper. Regional depth expansion recovered more high-only losses than radius expansion (36.4% versus 8.2%). In tracked chinstrap excursions, ten deeper dive cycles cost about 3 additional minutes versus 154 minutes for a longer return trip. High emissions still left substantial unmatched conditions.'),
('3. Importance and timeliness','Breeding animals cannot simply relocate with climate. The analysis identifies vertical flexibility and asymmetric time budgets as potential mechanisms of local compensation, while revealing why model grid grain can obscure movement at the scale of individual foraging trips.'),
('4. Fit to GCB','The study integrates multi-model climate projections with biologging, prey observations and optimal foraging theory to investigate how behaviour could mediate climate exposure in breeding marine predators. It also shows why behavioural flexibility cannot substitute for emissions mitigation.'),
('5. Biological and global-change aspects','Central-place foraging and repeated diving constrain a parent’s time budget. Future temperature–salinity displacement creates unequal opportunities for vertical and horizontal search. We quantify environmental access, not future prey abundance, energy intake or observed adaptation.'),
('6. Three recent relevant papers (verify recency before submission)','Rizzi et al. (2026), 3D climate velocity; Krumhardt et al. (2026), emergent Antarctic climate signals; Gruenburg et al. (2025), vertical climate velocity. Full citations are in the manuscript.'),
('7. Five potential reviewers (author verification required)','Kyle H. Elliott (kyle.elliott@mcgill.ca); Malin Pinsky (mpinsky@ucsc.edu); Scott A. Shaffer (scott.shaffer@sjsu.edu); Alexa Fredston (afredsto@ucsc.edu); Emily Shepard (e.l.c.shepard@swansea.ac.uk). Provisional; confirm conflicts, affiliations and possible same-institution alternatives before submission.')]
for h,a in qs:
    assert len(a.split())<=50,(h,len(a.split()))
    cover.add_heading(h,level=2);cover.add_paragraph(a)
for q in cover.paragraphs:
    q.paragraph_format.line_spacing=1.04
    q.paragraph_format.space_before=Pt(4 if q.style.name=='Heading 2' else 0)
    q.paragraph_format.space_after=Pt(4)
    if q.style.name=='Normal':
        for run in q.runs: run.font.size=Pt(11)
revise_header(cover);cover.save('mina_GCB_cover_letter.docx')
Path('REVIEWER_SOURCES.md').write_text('# Provisional reviewers — verify author and data conflicts before submission\n\n- Kyle Elliott: https://www.mcgill.ca/macdonald/kyle-elliott\n- Malin Pinsky: https://campusdirectory.ucsc.edu/cd_detail?uid=mpinsky\n- Scott Shaffer: https://www.sjsu.edu/people/scott.shaffer/index.html\n- Alexa Fredston: https://directory.ucsc.edu/cd_detail?guid=G097258264\n- Emily Shepard: https://www1-jetnexus.swan.ac.uk/staff/e.l.c.shepard/\n',encoding='utf-8')
print('Abstract words:',len(p[3].text.split()))
print('Completed r6 editing; author confirmation, reviewer conflicts and permanent archive remain pending.')
