from pathlib import Path
from copy import deepcopy
from docx import Document
import sys,json,re,shutil,fitz,pandas as pd
root=Path(sys.argv[1]);source=Path(sys.argv[2]);sub=root/'submission'
e=pd.read_csv(source/'ensemble_scores.csv');a=pd.read_csv(source/'model_scores.csv')
end=e.query("label=='calendar_2081' and target==45").set_index('scenario')
assert list(end.models)==[13,13,13] and list(end.positive_models)==[12,13,13]
hi=end.loc['ssp585'];lo=end.loc['ssp126']
assert round(hi.future,3)==.046 and 0.025<lo.future<0.026 and round(hi.outside_screen*100)==91
h=a.query("target==45 and label=='calendar_2081' and scenario=='ssp585'")
assert (h.change>0).sum()==13 and (h.screen_future>0).sum()==9 and (h.minus1>0).sum()==10
rep=root/'reproduction'/'krill_thermal';shutil.copytree(source,rep)
d=Document(sub/'mina_GCB_manuscript.docx');p=d.paragraphs
assert p[40].text.startswith('We grouped January') and 'not detectably deeper' in p[60].text
add={
40:" Separately, we projected the temperature component of the empirical krill growth model of Atkinson et al. (2006), holding food and body size constant, at 30 and 45 m across the 13 CMIP6 models and 38 tiles. This exploratory application uses local temperature instead of the original upper-water proxy; deeper layers, temperature offsets and a restricted temperature screen were evaluated in SI section 20.",
60:" The projected thermal growth component nevertheless favoured 45 over 30 m by 2081–2100 in 12 of 13 models under low emissions and all 13 under moderate and high emissions. Under high emissions the advantage increased in all 13 models relative to the historical period (ensemble mean difference 0.046 versus 0.014 mm per day). The high-emissions mean remained positive with ±1°C offsets and in the restricted temperature screen, although the latter retained only 9% of the paired weight and nine models (SI section 20).",
69:" A growing thermal advantage at depth therefore offers a potential physiological link between the water-column changes and prey habitat. It does not establish that krill will occupy these layers, where food availability and other ecological processes can alter realized growth."
}
for i,t in add.items():
    assert len(p[i].runs)==1;p[i].runs[0].text+=t
q=p[84].insert_paragraph_before("Atkinson, A., Shreeve, R. S., Hirst, A. G., Rothery, P., Tarling, G. A., Pond, D. W., Korb, R. E., Murphy, E. J., & Watkins, J. L. (2006). Natural growth rates in Antarctic krill (Euphausia superba): II. Predictive models based on food, temperature, body length, sex, and maturity stage. Limnology and Oceanography, 51, 973–987. https://doi.org/10.4319/lo.2006.51.2.0973",p[84].style)
if p[84].runs[0]._r.rPr is not None:q.runs[0]._r.insert(0,deepcopy(p[84].runs[0]._r.rPr))
def version(d):
    for sec in d.sections:
        for par in sec.header.paragraphs:
            for r in par.runs:r.text=r.text.replace('08r14.2','08r14.3')
version(d);d.save(sub/'mina_GCB_manuscript.docx')
c=Document(sub/'mina_GCB_cover_letter.docx');version(c);c.save(sub/'mina_GCB_cover_letter.docx')
f=sub/'mina_GCB_supporting_information.pdf';pdf=fitz.open(f);assert len(pdf)==33
for page in pdf:
    changes=[]
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for sp in l['spans']:
                old=sp['text'];new=old.replace('GCB-08r14.2','GCB-08r14.3')
                new=re.sub(r'(SI\s*\|\s*\d+\s*/\s*)33\b',r'\g<1>34',new)
                if new!=old:
                    changes.append((sp['origin'],new,'hebo' if sp['flags']&16 else 'helv',sp['size'],sp['color']))
                    page.add_redact_annot(fitz.Rect(sp['bbox']),fill=(1,1,1))
    if changes:
        page.apply_redactions(images=0,graphics=0,text=0)
        for xy,t,font,size,col in changes:page.insert_text(xy,t,fontname=font,fontsize=size,color=tuple(((col>>sh)&255)/255 for sh in (16,8,0)))
pdf[0].insert_text((58,429),"20 Krill thermal growth component by depth - p. 34",fontsize=10,fontname='helv')
page=pdf.new_page(width=595.28,height=841.89)
def tx(x,y,t,size=10,bold=False,color=(0,0,0)):page.insert_text((x,y),t,fontsize=size,fontname='hebo' if bold else 'helv',color=color)
def tb(y,h,t,size=9.5):
    assert page.insert_textbox(fitz.Rect(58,y,537,y+h),t,fontsize=size,fontname='helv',lineheight=1.2)>=0,(y,t)
tx(40,22,"GCB-08r14.3 / Supporting Information",8,color=(.3,.4,.45));tx(516,825,"SI | 34 / 34",8)
tx(58,67,"20  Krill thermal growth component by depth",15,True)
tb(84,104,"Exploratory application of Atkinson et al. (2006), Table 5 model 3: f(T) = 0.0078 T - 0.0101 T^2 mm per day. The additive temperature term is compared at fixed food and body size using local potential temperature, rather than the upper-water temperature proxy in the original model. DJF climatologies, 38 tiles, 100-km search, paired cells and months; linear interpolation between wet native levels only. Tile means and then model means have equal weight. Positive contrasts indicate a larger thermal component at depth, not actual growth or prey presence.")
# Chart: ensemble mean 45 m minus 30 m thermal component, same 13 models for calendar periods.
tx(58,193,"A  Thermal contrast at 45 m relative to 30 m",11,True)
x0,x1,y0,y1=100,526,220,398
def yy(v):return y1-(v/.055)*(y1-y0)
for v in [0,.01,.02,.03,.04,.05]:
    y=yy(v);page.draw_line((x0,y),(x1,y),color=(.85,.88,.9),width=.6);tx(64,y+3,f"{v:.2f}",8)
tx(63,213,"mm/day",8)
years=[2021,2041,2061,2081];xs=[x0+(x1-x0)*i/3 for i in range(4)]
for x,yr in zip(xs,years):tx(x-13,414,str(yr),8)
colors={'ssp126':(.12,.45,.62),'ssp245':(.20,.58,.36),'ssp585':(.80,.27,.19)}
for s,col in colors.items():
    g=e.query("target==45 and scenario==@s and label.str.startswith('calendar')",engine='python').sort_values('label')
    assert len(g)==4 and (g.models==13).all()
    ys=[yy(v) for v in g.future]
    for i in range(3):page.draw_line((xs[i],ys[i]),(xs[i+1],ys[i+1]),color=col,width=1.8)
    for x,y in zip(xs,ys):page.draw_circle((x,y),2.7,color=col,fill=col)
    tx(293+list(colors).index(s)*78,205,s.upper(),8,color=col)
tx(58,437,"20-year window start; lines show model-equal means, not confidence intervals.",8)
tx(58,462,"B  Late-century contrasts and sensitivity",11,True)
cols=[58,127,209,276,341,414,482]
for x,t in zip(cols,["Scenario","45 m","Positive","75 m","Positive","100 m","Positive"]):tx(x,483,t,9,True)
page.draw_line((58,489),(537,489),color=(.6,.65,.68))
for i,s in enumerate(colors):
    g=e.query("scenario==@s and label=='calendar_2081'").set_index('target')
    vals=[s.upper(),f"{g.loc[45,'future']:.3f}",f"{int(g.loc[45,'positive_models'])}/13",f"{g.loc[75,'future']:.3f}",f"{int(g.loc[75,'positive_models'])}/13",f"{g.loc[100,'future']:.3f}",f"{int(g.loc[100,'positive_models'])}/2"]
    for x,t in zip(cols,vals):tx(x,504+17*i,t,9)
tb(556,78,"Contrasts in mm/day; positive = models with higher thermal components at depth than at 30 m. All 13 models had full 38-tile support at 45 and 75 m (mean paired coverage 99.9% and 98.0%). At 100 m only two models bracketed the target with sufficient wet levels across all tiles; these are not a comparable ensemble. At 45 m, the high-emissions model range is 0.003-0.198 mm/day; historical mean 0.014, late-century mean 0.046, increased in 13/13 models.",9)
tb(635,130,"Sensitivity: At 45 m late-century contrasts with a common -1/+1 C temperature offset are 0.007/0.044 (SSP126), 0.015/0.055 (SSP245) and 0.024/0.068 (SSP585). In the latter, 10/13 and 13/13 models are positive, respectively. The conservative 0.5-3 C screen on both depths and periods retains 15%, 14% and 9% of paired weight and 10, 10 and 9 models, respectively; within the retained subsets all contributing models are positive (mean 0.023, 0.028, 0.034 mm/day). This is a screening interval, not the established calibration domain. Values outside it and modelled temperatures up to 8 C make absolute magnitude uncertain; food, life stage and vertical movement are unresolved. Full per-tile, model and warming-window outputs archived in reproduction/krill_thermal (Actions run 51782796019).",9)
tmp=sub/'si_tmp.pdf';pdf.save(tmp,garbage=3,deflate=True);pdf.close();tmp.replace(f)
m=json.loads((root/'SI_MANIFEST.json').read_text());m['changes'].append('r14.3: exploratory thermal krill analysis, section 20 on p34');(root/'SI_MANIFEST.json').write_text(json.dumps(m,indent=2)+'\n')
