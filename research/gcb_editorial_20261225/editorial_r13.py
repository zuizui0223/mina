"""Supervisor revision from the verified r12 artifact; no re-scoring."""
from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph
from copy import deepcopy
import json,sys,re
import pandas as pd
import fitz
root=Path(sys.argv[1]);sub=root/'submission';rep=root/'reproduction'/'editorial'
d=Document(sub/'mina_GCB_manuscript.docx');p=list(d.paragraphs)
old=json.loads((rep/'r11_original_paragraphs.json').read_text())
title="Warming deepens and depletes familiar ocean conditions near penguin breeding colonies"
short="Ocean change near penguin colonies"
assert p[0].text.startswith("Warming erodes") and p[56].text=="Discussion"
def replace(i,t):
    assert len(p[i].runs)==1,(i,len(p[i].runs))
    p[i].runs[0].text=t
def before(i,t,style=None):
    q=p[i].insert_paragraph_before(t,style or 'Normal')
    return q
def version(doc):
    for sec in doc.sections:
        for q in sec.header.paragraphs:
            for r in q.runs:r.text=r.text.replace('08r12','08r13')
# Keep italics and paragraph formatting in abstract.
replace(0,title);replace(1,'Running title: '+short)
a=p[4].runs
assert len(a)==5
a[0].text="Ocean warming changes the water column within the foraging ranges of breeding marine predators. Familiar conditions may move beyond routine dive depths even when colonies and foraging grounds remain in place. We examined projected temperature–salinity combinations near Antarctic penguin colonies using 13 climate models, biologging and prey observations. Near the Antarctic Peninsula, 99.9% of lost combinations recovered at another depth under high emissions reappeared exclusively deeper, about 21 m below their original layer. By late century, 9% of historical combinations remained unmatched within 100 m depth under low emissions, compared with 30% under high emissions. For observed Adélie ("
a[2].text=") search limits, a 25% increase in depth recovered more high-emissions-only losses than the same increase in radius. In chinstrap ("
a[4].text=") excursions, ten dives 25% deeper added an estimated 2.9 minutes, compared with 154 minutes for a 25%-longer return journey. Conditions lost under both emissions scenarios were less amenable to recovery by deeper diving. Observed feeding and krill depths overlapped the projected recovery band, although future prey distributions remain unknown. Climate change can therefore alter the depth, availability and accessibility of former water conditions within a breeding colony's foraging range; the ecological significance depends on prey distributions and diving capacity."
replace(7,"The ocean surrounding a breeding colony is not a two-dimensional feeding ground. Warming can change the vertical structure of water properties within the same horizontal area, leaving marine predators to encounter different conditions without travelling farther from land. For a penguin provisioning a chick, these changes affect two journeys: the commute from the nest to a feeding patch and the descent from the surface to prey. Central-place foraging theory predicts that more distant patches must compensate for greater travel costs (Orians & Pearson, 1979). Optimal-diving theory describes how descent, ascent, underwater feeding and surface recovery compete for time and oxygen (Kramer, 1988; Houston & Carbone, 1992). Together these theories suggest that the location of familiar conditions in three dimensions may affect the options available to a returning parent.")
replace(12,"We addressed three linked questions: where do familiar water conditions reappear when they disappear from the original layer; how do their availability and depth change across warming levels and emissions scenarios; and how do vertical and horizontal search opportunities compare under observed foraging limits and time costs? We also examined whether present-day prey and feeding observations overlap the projected recovery depths. These questions were developed through successive exploratory analyses, not tested as a preregistered set of predictions.")
# Reintroduce source-supported methodological detail without changing order or main figures.
replace(24,old[28])
replace(25,old[29])
before(24,old[26].replace('Supporting Information, P2; technical archive Regional Appendix','SI P2 and technical archive Regional Appendix'))
before(24,old[27].replace('Supporting Information, Table R1','SI Table R1'))
replace(27,old[37])
replace(28,old[38])
before(29,old[39])
replace(29,old[40]+' '+old[41])
replace(31,old[43])
replace(32,old[44])
replace(33,old[45])
replace(34,old[46])
replace(35,old[47])
before(38,"Video annotations were paired to depth at the second of each event (Oosthuizen et al., 2025). We describe events as apparent captures because observers included directed head strikes when prey were hard to see. We assessed repeated use, maximum dive depth and rates per minute relative to neighbouring bands (SI Tables B4–B5).")
replace(42,"Familiar conditions become scarcer as warming increases")
# Count existing model rows, not a new analysis.
g=pd.read_csv(root/'reproduction/warming/gwl_model.csv')
x=g[(g.label=='gwl_4')&(g.method=='SD1')&(g.scenario=='ssp585')]
assert len(x)==10 and (x.residual_depth100>1e-10).sum()==4 and (x.baseline_loss>1e-10).sum()==10
assert 0.77 < x.residual_depth100.max() < 0.78
replace(43,"In ten common high-emissions models, near-30-m loss increased from 35.0% at approximately 3°C to 56.1% at 4°C global warming. Searching to 100 m recovered 82.0% and 70.8% of the ensemble-mean lost mass, respectively; residual loss rose from 6.3% to 16.4% of all historical conditions (Fig. 2a). At 4°C all ten models lost some conditions at the reference layer, but only four retained losses after the 100-m search; model-level residuals ranged from 0 to 77.3%. Across all 13 models, late-century residual loss was 9.0%, 14.2% and 29.5% under low, moderate and high emissions (Fig. 2b). The ensemble 3–4°C contrast persisted across matching tolerances and the lower-error five-model subset, with variable magnitude (SI section 17).")
woa=pd.read_csv(root/'reproduction/warming/woa_13.csv')
before(44,f"Against WOA23, model-level historical temperature RMSE ranged from {woa.T_RMSE.min():.2f} to {woa.T_RMSE.max():.2f}°C and practical salinity RMSE from {woa.S_RMSE.min():.2f} to {woa.S_RMSE.max():.2f}. These are pooled upper-100-m climatological comparisons rather than estimates of prediction error at individual foraging sites. The lower-error model selection and sensitivity results are reported in SI section 17.")
before(45,old[70]+' '+old[71])
replace(45,old[75].replace('Supporting Information,','SI'))
replace(47,old[60])
before(48,old[61]+' '+old[62]+' '+old[63])
replace(48,old[64])
replace(50,old[66].replace('SI Table S19','Fig. 3c; SI Table S19'))
replace(51,old[67].replace(' The decline in five-column support is shown in Fig. 4b.',''))
# Discussion: physical mechanism and limits before foraging implications, no claim of habitat or prey loss.
replace(57,"The projected change in the ocean around breeding colonies is not simply a reduction in the area containing familiar surface conditions. For conditions that could still be found in the upper 100 m, the new locations were overwhelmingly deeper than the original layer. Our adjacent-layer comparison, which gives only one level on either side of the reference level, shows that this direction is not simply a consequence of allowing a greater number of layers below it. The selected lower matches tended to be cooler and saltier than the future reference layer in the same column. This vertical contrast explains how the historical temperature and salinity combination can persist at depth while becoming uncommon near the surface, without implying that a particular prey species follows it.")
before(58,"This distinction is particularly important in the Southern Ocean, where projections of surface freshening do not exhaust the possible hydrographic responses to warming. Satellite observations reveal a circumpolar increase in surface salinity south of 50°S since 2015 following a longer period of freshening (Silvano et al., 2025). This change is not a direct observation of conditions at our coastal tiles or depths, and the period differs from our historical and future climatologies. It nonetheless cautions against reading the projected deepening as an observed trend or treating warming and freshening as an inevitable local pair. Changes in mixing, freshwater input, sea ice and circulation may alter the direction and persistence of temperature–salinity matches. The WOA23 comparison evaluates historical climatologies, not the ability of the models to reproduce this recent reversal; continued depth-resolved observations are needed to establish whether the projected displacement occurs around the colonies.")
before(58,"The warming comparison indicates a growing loss of familiar conditions at the reference layer, while the depth distribution of the surviving matches determines the value of searching farther down. The decline in conditional recovery from 3°C to 4°C is an ensemble result: six of ten models had no residual loss after a 100-m search at 4°C. It is therefore not evidence that most models predict complete disappearance, nor a biological warming threshold. The late-century difference among emissions scenarios is the more direct conservation comparison for these fixed reference conditions. Even permitting deeper searches leaves a greater ensemble-mean loss under high emissions. Similarly, the paired calendar and warming-level diagnostics indicate that global mean warming is not a unique descriptor of local conditions; they do not establish ocean memory or the timing of local physical changes.")
replace(58,old[78].replace('Supporting Information, section 17','SI section 17').replace('The value of vertical proximity depended on what was lost.','The geographical and vertical distribution of the remaining conditions determines what a parent could encounter.'))
replace(59,old[79])
replace(60,old[80])
replace(61,old[81])
replace(62,old[82])
replace(63,"The ecological interpretation is conditional on what the water properties represent to predators and prey. The same temperature and salinity combination is neither a fitted prey niche nor a guarantee of equivalent food abundance. Other properties, such as oxygen, food supply and stratification, and the behaviour and life stage of krill can change independently of the match. The physical tolerances delimit an environmental comparison, not the physiological tolerance of a penguin or a prey taxon. At the broader tolerance most Signy excursions had no initial loss at all, whereas narrower definitions generated more opportunities for additional search. The Palmer transfer adds an independent example in which the gain from depth depended on the class of lost conditions, but the number of supported excursions is small and stringent GPS screening removed support. Neither example supports ranking the species by climate vulnerability.")
replace(64,old[84]+' '+old[85].replace('The key ecological prediction is thus not universally deeper diving.','The resulting ecological expectation is not universally deeper diving.'))
# Add verified reference in alphabetical location with the same native reference style.
ref="Silvano, A., Narayanan, A., Catany, R., Olmedo, E., González-Gambau, V., Turiel, A., Sabia, R., Mazloff, M. R., Spira, T., Haumann, F. A., & Naveira Garabato, A. C. (2025). Rising surface salinity and declining sea ice: A new Southern Ocean state revealed by satellites. Proceedings of the National Academy of Sciences, 122, e2500440122. https://doi.org/10.1073/pnas.2500440122"
ref_anchor=next(q for q in p[75:] if q.text.startswith('Statscewich'))
q=ref_anchor.insert_paragraph_before(ref,ref_anchor.style)
version(d);d.save(sub/'mina_GCB_manuscript.docx')
c=Document(sub/'mina_GCB_cover_letter.docx')
for i,t in {1:title,3:"How do ocean warming and emissions change the depth and availability of familiar water conditions within breeding penguins' foraging ranges, and what do these changes imply for vertical and horizontal search?",5:"Recovered conditions occur overwhelmingly deeper. Late-century residual loss within 100 m rises from 9% under low emissions to 30% under high emissions. Tracking-based time estimates and paired local searches reveal directional differences conditional on which conditions disappear.",7:"Climate change can alter the ocean within a breeding colony's range without moving the colony. Linking water-column change to parental travel and diving costs connects three-dimensional climate exposure with central-place foraging and optimal diving.",9:"We combine multi-model projections, observed ocean climatology, biologging and prey observations to distinguish changes in water-column conditions from the ecological opportunities and constraints faced by breeding predators."}.items():
 assert len(c.paragraphs[i].runs)==1
 c.paragraphs[i].runs[0].text=t
version(c);c.save(sub/'mina_GCB_cover_letter.docx')
# SI: only title and version labels; all evidence pages and figures remain in place.
f=sub/'mina_GCB_supporting_information.pdf';pdf=fitz.open(f)
for i,page in enumerate(pdf):
    patches=[]
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                txt=s['text']
                if 'GCB-08r12' in txt or (i==0 and txt.startswith('Warming erodes the potential')):
                    new=title if txt.startswith('Warming erodes') else txt.replace('GCB-08r12','GCB-08r13')
                    rect=fitz.Rect(s['bbox']); font='hebo' if s['flags']&16 else 'helv'; size=s['size']
                    if fitz.get_text_length(new,fontname=font,fontsize=size)>page.rect.width-2*rect.x0-8:
                        size=min(size,(page.rect.width-2*rect.x0-8)/fitz.get_text_length(new,fontname=font,fontsize=1))
                    patches.append((s['origin'],new,font,size,s['color']))
                    page.add_redact_annot(rect,fill=(1,1,1))
    if patches:
        page.apply_redactions(images=0,graphics=0,text=0)
        for xy,t,font,size,color in patches:
            rgb=tuple(((color>>shift)&255)/255 for shift in (16,8,0))
            page.insert_text(xy,t,fontname=font,fontsize=size,color=rgb)
assert len(pdf)==33
tmp=sub/'si_r13_tmp.pdf';pdf.save(tmp,garbage=3,deflate=True);pdf.close();tmp.replace(f)
m=json.loads((root/'SI_MANIFEST.json').read_text());m['changes'].append('r13 title and version, unchanged reviewer evidence and figures');(root/'SI_MANIFEST.json').write_text(json.dumps(m,indent=2)+'\n')
print('r13 editorial revision complete')
