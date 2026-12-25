from pathlib import Path
from docx import Document
import sys,json,re,shutil,fitz,pandas as pd
root=Path(sys.argv[1]);src=Path(sys.argv[2]);sub=root/'submission'
a=pd.read_csv(src/'model_scores.csv').query("target==45 and label=='calendar_2081'")
assert len(a)==39 and (a.groupby('scenario').size()==13).all()
m=a.groupby('scenario').mean(numeric_only=True);hi=m.loc['ssp585'];lo=m.loc['ssp126']
assert round(hi.abs30,3)==-.058 and round(hi.absdeep,3)==-.026 and round(hi.vs_old30,3)==-.012
assert round(hi.tempdeep,2)==1.50 and round(lo.temp30,2)==1.45
assert round(hi.uniform_change/hi.change*100)==78 and hi.screen_vs_old30>0
h=a.query("scenario=='ssp585'");assert (h.vs_old30<0).sum()==8 and h.screen_vs_old30.notna().sum()==9
rep=root/'reproduction'/'krill_thermal_absolute';shutil.copytree(src,rep)
d=Document(sub/'mina_GCB_manuscript.docx');p=d.paragraphs
def replace(i,old,new):
    rr=[r for r in p[i].runs if old in r.text];assert len(rr)==1,(i,old)
    rr[0].text=rr[0].text.replace(old,new)
replace(4,"Present-day krill and feeding depths overlapped projected recovery depths.","Present-day krill and feeding depths overlapped projected recovery depths, although a short survey found no evidence that krill swarms tracked matching water.")
replace(40,"deeper layers, temperature offsets and a restricted temperature screen were evaluated in SI section 20.","deeper layers, temperature offsets and a restricted temperature screen were evaluated in SI section 20. We also compared the temperature component with the paired historical 30 m reference.")
replace(60,"Under high emissions the advantage increased in all 13 models relative to the historical period (ensemble mean difference 0.046 versus 0.014 mm per day).","Under high emissions the relative contrast increased in all 13 models (ensemble mean 0.046 versus 0.014 mm per day historically), but the component declined on average at both depths (−0.058 at 30 m; −0.026 at 45 m; mm per day). The late-century 45 m component was below historical 30 m on average (−0.012 mm per day; eight of 13 models), although the mean sign reversed in the restricted screen. Mean 45 m temperature under high emissions (1.50°C) was similar to 30 m under low emissions (1.45°C).")
replace(60,"The high-emissions mean remained positive","The high-emissions 45 m minus 30 m contrast remained positive")
replace(69,"A growing thermal advantage at depth therefore offers a potential physiological link between the water-column changes and prey habitat. It does not establish that krill will occupy these layers, where food availability and other ecological processes can alter realized growth.","The widening thermal contrast reflects more rapid deterioration in the shallower water, rather than average improvement at depth. It offers a potential physiological basis for relative refuge, but not evidence that krill will occupy these layers, where food availability and other ecological processes can alter realized growth.")
def version(doc):
    for sec in doc.sections:
        for par in sec.header.paragraphs:
            for r in par.runs:r.text=r.text.replace('08r14.3','08r14.4')
version(d);d.save(sub/'mina_GCB_manuscript.docx')
c=Document(sub/'mina_GCB_cover_letter.docx');version(c);c.save(sub/'mina_GCB_cover_letter.docx')
f=sub/'mina_GCB_supporting_information.pdf';pdf=fitz.open(f);assert len(pdf)==34
for page in pdf:
    changes=[]
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for sp in l['spans']:
                if 'GCB-08r14.3' in sp['text']:
                    changes.append((sp['origin'],sp['text'].replace('GCB-08r14.3','GCB-08r14.4'),'hebo' if sp['flags']&16 else 'helv',sp['size'],sp['color']))
                    page.add_redact_annot(fitz.Rect(sp['bbox']),fill=(1,1,1))
    if changes:
        page.apply_redactions(images=0,graphics=0,text=0)
        for xy,t,fo,size,col in changes:page.insert_text(xy,t,fontname=fo,fontsize=size,color=tuple(((col>>sh)&255)/255 for sh in (16,8,0)))
page=pdf[-1]
msg=("Paired historical check (mm/day): changes at 30 m / 45 m / future 45 m minus historical 30 m: SSP126 -0.012 / -0.0004 / +0.014; SSP245 -0.028 / -0.007 / +0.007; SSP585 -0.058 / -0.026 / -0.012 (8/13 negative; screened mean +0.005, 9 models). Holding the historical vertical temperature difference fixed and applying the 30 m warming to both depths gives a +0.025 contrast increase under SSP585, 78% of the actual +0.032. The Model 3 optimum is 0.386 C (Table 5: 0.4 C; abstract: about 0.5 C). Paired monthly cell-level contrasts, same support and weights; all original outputs exactly reproduced. Actions 51791626312.")
assert page.insert_textbox(fitz.Rect(58,726,537,807),msg,fontsize=8.7,fontname='helv',lineheight=1.15)>=0
tmp=sub/'si_tmp.pdf';pdf.save(tmp,garbage=3,deflate=True);pdf.close();tmp.replace(f)
j=json.loads((root/'SI_MANIFEST.json').read_text());j['changes'].append('r14.4: null result in abstract, relative vs absolute thermal change, historical comparator and coefficient confirmation in section 20');(root/'SI_MANIFEST.json').write_text(json.dumps(j,indent=2)+'\n')

