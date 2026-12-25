from pathlib import Path
from docx import Document
import json,sys,fitz,re
root=Path(sys.argv[1]);s=root/'submission';p=root/'reproduction'/'krill_tracking';p.mkdir(exist_ok=True)
summary=json.loads(Path(sys.argv[2]).read_text())
x=summary['primary'];a=x['analogue'];assert x['matched_profiles']==713 and x['dates']==12 and x['matched_centres']==2656 and round(a['slope_m_per_10m'],2)==-.49
d=Document(s/'mina_GCB_manuscript.docx');q=d.paragraphs
assert q[40].text.startswith('We grouped January')
assert q[60].text.startswith('Near Palmer Deep Canyon')
assert q[69].text.startswith('The observed use')
for i,t in {40:" In an exploratory within-date analysis, we also related detected swarm-centre depths to the local depth of the closest match to representative 30 m water, adjusting for location and hour (SI section 12).",60:" Within sampling dates, however, detected krill swarm centres were not detectably deeper where the closest temperature–salinity match was deeper (−0.49 m per 10 m; 95% date-bootstrap interval −1.86 to 1.14 m; 713 matched profiles over 12 dates).",69:" The contemporary swarm analysis suggests that the vertical redistribution of familiar water and that of prey may be decoupled; their future overlap will depend on prey responses as well as predator behaviour."}.items():
    assert len(q[i].runs)==1;q[i].runs[0].text+=t
def version(d):
    for sec in d.sections:
        for par in sec.header.paragraphs:
            for r in par.runs:r.text=r.text.replace('08r14.1','08r14.2')
version(d);d.save(s/'mina_GCB_manuscript.docx')
d=Document(s/'mina_GCB_cover_letter.docx');version(d);d.save(s/'mina_GCB_cover_letter.docx')
f=s/'mina_GCB_supporting_information.pdf';pdf=fitz.open(f);assert len(pdf)==33
page=pdf[19]
msg=("Palmer prey-tracking sensitivity (exploratory). Within 12 Jan–Feb 2020 dates, 2,656 detections (10–<50 m) matched 713 profiles within 500 m/300 s. Reference 30 m water: 1.345°C, salinity 33.629; closest match in 10–49 m. Equal-date models adjusted latitude, longitude and hour; 9,999 valid date-bootstrap draws. Slopes (m per 10 m; 95% interval), T–S match / mixed-layer depth: primary −0.49 [−1.86, 1.14] / −0.65 [−1.58, 0.18]; −1 dbar −1.19 [−2.53, 0.44] / −0.65 [−1.57, 0.17]; +1 dbar −0.43 [−1.43, 1.00] / −0.63 [−1.53, 0.19]; 250 m −0.44 [−1.71, 1.05] / −0.62 [−1.56, 0.17]; all depths +0.41 [−1.29, 2.29] / +0.53 [−0.62, 1.41]. Detected swarms are not individually tracked; no evidence of vertical T–S tracking in this short survey. Source: Actions 50598446535; archived protocol, code and full summary.")
msg=msg.replace('−','-').replace('–','-')
assert page.insert_textbox(fitz.Rect(59.7,711,535,808),msg,fontsize=8.6,fontname='helv',lineheight=1.12)>=0
for page in pdf:
    patches=[]
    for b in page.get_text('dict')['blocks']:
        for line in b.get('lines',[]):
            for sp in line['spans']:
                if 'GCB-08r14.1' in sp['text']:
                    rect=fitz.Rect(sp['bbox']);t=sp['text'].replace('GCB-08r14.1','GCB-08r14.2')
                    patches.append((sp['origin'],t,'hebo' if sp['flags']&16 else 'helv',sp['size'],sp['color']))
                    page.add_redact_annot(rect,fill=(1,1,1))
    if patches:
        page.apply_redactions(images=0,graphics=0,text=0)
        for xy,t,font,size,col in patches:page.insert_text(xy,t,fontname=font,fontsize=size,color=tuple(((col>>sh)&255)/255 for sh in (16,8,0)))
tmp=s/'tmp_si.pdf';pdf.save(tmp,garbage=3,deflate=True);pdf.close();tmp.replace(f)
(p/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
m=json.loads((root/'SI_MANIFEST.json').read_text());m['changes'].append('r14.2: Palmer within-date prey tracking result, main and SI p20');(root/'SI_MANIFEST.json').write_text(json.dumps(m,indent=2)+'\n')
