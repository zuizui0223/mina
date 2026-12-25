"""Four scoped final edits to r14; no analyses, results, titles or figures changed."""
from pathlib import Path
from docx import Document
from copy import deepcopy
import json,sys,fitz
root=Path(sys.argv[1]);sub=root/'submission';rep=root/'reproduction'/'editorial'
d=Document(sub/'mina_GCB_manuscript.docx');p=list(d.paragraphs)
assert p[0].text=="Ocean warming reorganises the three-dimensional foraging environment of breeding penguins"
assert p[69].text.startswith("The observed use")
old=[q.text for q in p]
def change(i,t):
    assert len(p[i].runs)==1
    p[i].runs[0].text=t
def version(doc):
    for sec in doc.sections:
        for q in sec.header.paragraphs:
            for r in q.runs:r.text=r.text.replace('08r14','08r14.1')
# 1. Place the question in directly relevant penguin climate-response literature.
change(7,old[7].replace("Marine predators have another dimension in which to respond.","In penguins, climate-related changes in sea ice and ocean conditions are associated with shifts in distributions and long-term population trends (Forcada & Trathan, 2009; Iles et al., 2020), while marine and terrestrial extremes can affect the same species over their annual cycle (Gimeno et al., 2025). Even neighbouring populations can differ in their response to ocean warming (Brisson-Curadeau et al., 2023). Marine predators have another dimension in which to respond."))
change(8,old[8].replace("At Signy Island,","The diving effort and breeding performance of Adélie penguins have also been linked to sea-ice conditions (Le Guen et al., 2018). At Signy Island,"))
# 4. Name the separate empirical datasets, locations and measurements.
change(69,old[69].replace("At the three study areas, krill swarms, repeated penguin dives and apparent captures overlapped the projected 40 to <50 m recovery band.","Acoustic krill detections near Palmer Deep Canyon, repeated penguin dives at Signy, and camera-recorded apparent captures at Monroe and Powell each overlapped the projected 40 to <50 m recovery band."))
# 3. Restore the exact distinction between projected redistribution and observed trends.
change(71,old[71].replace("It is not a local coastal trend test,","The projected deepening should therefore not be interpreted as an observed temporal trend around the colonies. The satellite result is not a local coastal trend test,"))
# 2. Concrete, conditional management implications with relevant fishery literature.
change(72,old[72]+" Krill fisheries add a local pressure to this climate context: tracking studies have documented overlap between krill fishing and predator foraging areas and depths, including during the penguin breeding season in the Scotia Sea and South Orkney Islands (Hinke et al., 2017; Warwick-Evans et al., 2018). A changing water column could alter where such overlap occurs and how readily parents can reach profitable prey. Ecosystem-based fishery management would benefit from monitoring the seasonal depth distribution of krill and penguin feeding alongside the location and timing of catches. The present projections can motivate that monitoring but do not quantify future fishery competition or justify specific catch limits.")
change(73,old[73].replace("Simultaneous prey profiles, tracking and chick provisioning could distinguish these alternatives.","Simultaneous acoustic prey profiles, depth-resolved tracking and chick provisioning measurements across seasons could distinguish these alternatives and identify depths important to breeding predators."))
# Bibliography in alphabetical order, preserving existing paragraphs and style.
refs=[
(86,"Brisson-Curadeau, É., Elliott, K., & Bost, C.-A. (2023). Contrasting bottom-up effects of warming ocean on two king penguin populations. Global Change Biology, 29, 998–1008. https://doi.org/10.1111/gcb.16519"),
(97,"Forcada, J., & Trathan, P. N. (2009). Penguin responses to climate change in the Southern Ocean. Global Change Biology, 15, 1618–1630. https://doi.org/10.1111/j.1365-2486.2009.01909.x"),
(99,"Gimeno, M., Ramírez, F., Coll, M., Chiaradia, A., & Artana, C. (2025). Cumulative extreme events threaten penguin habitats across the Southern Hemisphere. Global Change Biology, 31, e70562. https://doi.org/10.1111/gcb.70562"),
(101,"Hinke, J. T., Cossio, A. M., Goebel, M. E., Reiss, C. S., Trivelpiece, W. Z., & Watters, G. M. (2017). Identifying risk: Concurrent overlap of the Antarctic krill fishery with krill-dependent predators in the Scotia Sea. PLOS ONE, 12, e0170132. https://doi.org/10.1371/journal.pone.0170132"),
(102,"Iles, D. T., Lynch, H., Ji, R., Barbraud, C., Delord, K., & Jenouvrier, S. (2020). Sea ice predicts long-term trends in Adélie penguin population growth, but not annual fluctuations: Results from a range-wide multiscale analysis. Global Change Biology, 26, 3788–3798. https://doi.org/10.1111/gcb.15085"),
(105,"Le Guen, C., Kato, A., Raymond, B., Barbraud, C., Beaulieu, M., Bost, C.-A., Delord, K., MacIntosh, A. J. J., Meyer, X., Raclot, T., Sumner, M., Takahashi, A., Thiebot, J.-B., & Ropert-Coudert, Y. (2018). Reproductive performance and diving behaviour share a common sea-ice concentration optimum in Adélie penguins (Pygoscelis adeliae). Global Change Biology, 24, 5304–5317. https://doi.org/10.1111/gcb.14377"),
(125,"Warwick-Evans, V., Ratcliffe, N., Lowther, A. D., Manco, F., Ireland, L., Clewlow, H. L., & Trathan, P. N. (2018). Using habitat models for chinstrap penguins Pygoscelis antarctica to advise krill fisheries management during the penguin breeding season. Diversity and Distributions, 24, 1756–1771. https://doi.org/10.1111/ddi.12817")]
for index,ref in refs:
    q=p[index].insert_paragraph_before(ref,p[index].style)
    if p[index].runs and p[index].runs[0]._r.rPr is not None:
        q.runs[0]._r.insert(0,deepcopy(p[index].runs[0]._r.rPr))
version(d);d.save(sub/'mina_GCB_manuscript.docx')
(rep/'r14_1_edit_crosswalk.json').write_text(json.dumps({"changed":{str(i):{"r14":old[i],"r14.1":p[i].text} for i in [7,8,69,71,72,73]},"new_references":[t for _,t in refs]},ensure_ascii=False,indent=2)+'\n')
c=Document(sub/'mina_GCB_cover_letter.docx');version(c);c.save(sub/'mina_GCB_cover_letter.docx')
# Only SI version labels change. Avoid touching body, figures or title.
f=sub/'mina_GCB_supporting_information.pdf';pdf=fitz.open(f);assert len(pdf)==33
for page in pdf:
    patches=[]
    for b in page.get_text('dict')['blocks']:
        for line in b.get('lines',[]):
            for s in line['spans']:
                if 'GCB-08r14' not in s['text']:continue
                rect=fitz.Rect(s['bbox']);new=s['text'].replace('GCB-08r14','GCB-08r14.1')
                font='hebo' if s['flags']&16 else 'helv'
                size=min(s['size'],(page.rect.width-2*rect.x0-8)/fitz.get_text_length(new,fontname=font,fontsize=1))
                patches.append((s['origin'],new,font,size,s['color']))
                page.add_redact_annot(rect,fill=(1,1,1))
    if patches:
        page.apply_redactions(images=0,graphics=0,text=0)
        for xy,t,font,size,color in patches:
            rgb=tuple(((color>>shift)&255)/255 for shift in (16,8,0))
            page.insert_text(xy,t,fontname=font,fontsize=size,color=rgb)
tmp=sub/'si_r14_1_tmp.pdf';pdf.save(tmp,garbage=3,deflate=True);pdf.close();tmp.replace(f)
m=json.loads((root/'SI_MANIFEST.json').read_text());m['changes'].append('r14.1 four scoped final editorial corrections; SI version label only');(root/'SI_MANIFEST.json').write_text(json.dumps(m,indent=2)+'\n')
print('r14.1 complete')
