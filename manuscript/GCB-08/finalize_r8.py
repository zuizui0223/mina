"""Build a compact reviewer supplement without deleting evidence. Run from the verified r6 artifact."""
from pathlib import Path
import re, subprocess, json, hashlib, shutil
from docx import Document
import fitz
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import Paragraph
from reportlab.lib.colors import HexColor
from xml.sax.saxutils import escape
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=Path('.')
S=P/'submission'; A=P/'reproduction'
S.mkdir(exist_ok=True); A.mkdir(exist_ok=True)
base='https://github.com/zuizui0223/mina/blob/review/gcb-08-r8/manuscript/GCB-08/'
table_url='https://github.com/zuizui0223/mina/blob/review/gcb-08-r8/manuscript/GCB-02/support/v0.23/TABLE_INDEX.csv'
archive_url=base+'mina_GCB_technical_archive.pdf'

# Exact old sources, combined without editing or dropping pages.
sources=[('Physical methods and sensitivities','physical_supplement'),('Biological supplement (r6)','biology'),('Regional appendix (r6)','regional_appendix'),('Extended supporting figures (r6)','extended_figures')]
archive=fitz.open(); atoc=[]; offsets={}
for label,key in sources:
    offsets[key]=len(archive)+1
    src=fitz.open(f'mina_GCB_{key}.pdf')
    atoc.append([1,label,len(archive)+1])
    archive.insert_pdf(src)
archive.set_toc(atoc)
archive.set_metadata({'title':'GCB-08r8 technical archive: unabridged r6 evidence','subject':'Original physical, biological, regional and extended-figure supplements'})
archive.save(A/'mina_GCB_technical_archive.pdf',garbage=4,deflate=True)
assert len(archive)==76

def replace_span(p,old,new):
    # Preserve surrounding runs and styling, including italic species names.
    whole=''.join(r.text for r in p.runs)
    if old not in whole:return 0
    count=0
    while old in whole:
        start=whole.index(old); end=start+len(old); at=0; found=False
        for r in p.runs:
            txt=r.text; nxt=at+len(txt)
            if nxt>start and at<end:
                a=max(0,start-at); b=min(len(txt),end-at)
                r.text=txt[:a]+(new if not found else '')+txt[b:]
                found=True
            at=nxt
        count+=1
        whole=''.join(r.text for r in p.runs)
        if old in new:break
    return count
def all_replace(doc,old,new):
    return sum(replace_span(p,old,new) for p in doc.paragraphs)
def update_header(doc):
    for sec in doc.sections:
        for p in sec.header.paragraphs:
            replace_span(p,'08r6','08r8')

m=Document('mina_GCB_manuscript.docx')
assert all_replace(m,'by 25% (11 deployments)','by 25% (12 deployments)')==1
assert all_replace(m,'the 11 Adélie deployments meeting the paired-record quality checks','the 12 Adélie paired-limit deployments; the separate repeated-dive analysis retained 11')==1
assert all_replace(m,'using 11 Adélie paired deployments','using 12 Adélie paired deployments')==1
all_replace(m,'Biology Supplement','Supporting Information')
all_replace(m,'(ST1, Table S13)','(Supporting Information, P1; technical archive ST1 and Table S13)')
all_replace(m,'(Regional Appendix, Table R1)','(Supporting Information, Table R1)')
all_replace(m,'(Regional Appendix and Fig. S4)','(Supporting Information, P2 and Fig. S4)')
all_replace(m,'(Regional Appendix).','(Supporting Information, P2; technical archive Regional Appendix).')
all_replace(m,'Supporting information documents native-depth controls, regional and biological sensitivity analyses, source inventories and the Antarctic surface context (Supporting Figures E1–E4).','Supporting Information contains the focal methods, sensitivity analyses and source index (Figures E1–E2, S4; Table R1). The separately accessible unabridged technical archive retains the broader Antarctic surface comparison (Figures E3–E4) and all earlier physical and regional diagnostics.')
update_header(m)
# Rebuild exactly the original chart with the corrected paired-limit denominator.
orig=Path('submit_r6.py').read_text()
start=orig.index('plt.rcParams.update('); end=orig.index("fig,axs=plt.subplots(2,1",start)
recipe=orig[start:end].replace('11 Adélie deployments','12 Adélie deployments')
assert '12 Adélie deployments' in recipe
oldpng=Path('Figure3_directional_cost.png').read_bytes()
exec(recipe,globals())
newpng=Path('Figure3_directional_cost.png').read_bytes()
matches=[part for part in m.part.package.parts if getattr(part,'blob',None)==oldpng]
assert len(matches)==1,len(matches)
matches[0]._blob=newpng
# Harmonise panel identifiers, preserving every data-bearing pixel.
# These are deterministic label-only edits to existing scientific plots.
from docx.oxml.ns import qn
from PIL import Image
from io import BytesIO
def update_panel_image(paragraph, name, size, rectangles, background, pointsize, colour, labels):
    blips=paragraph._p.xpath('.//a:blip')
    assert len(blips)==1
    part=m.part.related_parts[blips[0].get(qn('r:embed'))]
    original=Image.open(BytesIO(part.blob)).convert('RGB')
    assert original.size==size,(name,original.size)
    src=A/(name+'_before.png'); dst=A/(name+'.png')
    src.write_bytes(part.blob)
    cmd=['convert',str(src),'-fill',background,'-draw',' '.join('rectangle %s,%s %s,%s'%r for r in rectangles),'-font','DejaVu-Sans-Bold','-pointsize',str(pointsize),'-fill',colour,'-draw',' '.join("text %s,%s '%s'"%x for x in labels),str(dst)]
    subprocess.run(cmd,check=True)
    edited=Image.open(dst).convert('RGB')
    a=np.asarray(original); z=np.asarray(edited)
    different=(a!=z).any(axis=2)
    mask=np.zeros(different.shape,dtype=bool)
    for x0,y0,x1,y1 in rectangles:mask[y0:y1+1,x0:x1+1]=True
    assert not (different & ~mask).any(),(name,'non-label pixels changed')
    assert different.any()
    part._blob=dst.read_bytes()
    return int(different.sum())
p=m.paragraphs
fig2=next(i for i,v in enumerate(p) if v.text=='Figure 2')
fig4map=next(i for i,v in enumerate(p) if v.text=='Figure 4 (continued): regional geography')
label_pixels={}
label_pixels['Figure2']=update_panel_image(p[fig2+1],'Figure2_biology',(2368,2736),[(300,60,350,117),(1420,60,1472,117),(300,1178,345,1233),(300,2007,350,2073)],'white',50,'#111111',[(309,110,'a'),(1429,110,'b'),(308,1227,'c'),(309,2066,'d')])
label_pixels['Figure4cd']=update_panel_image(p[fig4map+1],'Figure4cd_geography',(2123,1390),[(87,41,132,85),(89,763,132,808)],'#f5f8f9',35,'#12354a',[(98,77,'c'),(99,801,'d')])
# Replace longest references first to avoid chained substitution.
def panel_refs(doc):
    for old,new in [('Fig. 2d,e','Fig. 2a,b'),('Fig. 2d','Fig. 2a'),('Fig. 2e','Fig. 2b'),('Fig. 2f','Fig. 2c'),('Fig. 2g','Fig. 2d')]:
        all_replace(doc,old,new)
panel_refs(m)
for old,new in [('(d) Nearest recovered','(a) Nearest recovered'),('(e) Daily shares','(b) Daily shares'),('(f) Frequency','(c) Frequency'),('(g) Signy deployments','(d) Signy deployments')]:
    assert replace_span(p[fig2+2],old,new)==1
for old,new in [('(A) Percentage','(c) Percentage'),('(B) Increase','(d) Increase')]:
    assert replace_span(p[fig4map+2],old,new)==1
assert all_replace(m,'(Fig. 4). Even when','(Fig. 4a,c,d). Even when')==1
# Make archived physical tables unambiguous in the focal text.
all_replace(m,'(Tables S6–S7).','(technical archive Tables S6–S7; indexed CSVs).')
all_replace(m,'References and Tables S6–S7.','References and technical archive Tables S6–S7 (indexed CSVs).')

m.save(S/'mina_GCB_manuscript.docx')

# Correct stale figure labels in the retained biological chapter, not the original archive.
b=Document('mina_GCB_biology.docx')
for old,new in [
 ('(Fig. 1), including the 38 original tiles','(main Fig. 4), including the 38 original tiles'),
 ('(Regional Appendix, Fig. 7)','(technical archive, Regional Appendix Fig. 7)'),
 ('(Regional Appendix, Table R1)','(Supporting Information, Table R1)'),
 ('(Fig. 3). Using 38 chinstrap','(Fig. E1). Using 38 chinstrap'),
 ('respectively (Fig. 4).','respectively (Fig. E2).'),
 ('all 27 models (Fig. 5).','all 27 models (technical archive Fig. E3).'),
 ('observed marine use (Fig. 6).','observed marine use (technical archive Fig. E4).'),
 ('Biology Supplement','Supporting Information')]:
    all_replace(b,old,new)
panel_refs(b)
update_header(b)
b.save(A/'biology_review.docx')
cover=Document('mina_GCB_cover_letter.docx');update_header(cover)
# Six official cover-letter questions; reviewer suggestions remain internal.
for q in list(cover.paragraphs):
    if q.text.startswith('7. Five potential reviewers') or q.text.startswith('Kyle H. Elliott'):
        q._p.getparent().remove(q._p)
assert len([q for q in cover.paragraphs if re.match(r'^[1-6]\. ',q.text)])==6
for i,q in enumerate(cover.paragraphs):
    if re.match(r'^[1-6]\. ',q.text):
        assert len(cover.paragraphs[i+1].text.split())<=50
cover.save(S/'mina_GCB_cover_letter.docx')

# Render editable revisions. (Original climate/behaviour results are not rerun.)
def render(files,out):
    subprocess.run([shutil.which('libreoffice') or shutil.which('soffice'),'-env:UserInstallation=file:///tmp/mina08r8','--headless','--convert-to','pdf','--outdir',str(out),*map(str,files)],check=True)
render([S/'mina_GCB_manuscript.docx',S/'mina_GCB_cover_letter.docx'],S)
render([A/'biology_review.docx'],A)

# Two short physical sections: the full protocol and every original sensitivity remain in technical archive.
styles=getSampleStyleSheet()
body=ParagraphStyle('body',fontName='Times-Roman',fontSize=11.1,leading=14.2,spaceAfter=6,textColor=HexColor('#182c35'))
sub=ParagraphStyle('sub',fontName='Helvetica-Bold',fontSize=13,leading=16,spaceAfter=8,textColor=HexColor('#1a535a'))
small=ParagraphStyle('small',parent=body,fontSize=10.25,leading=13.3)
heading=ParagraphStyle('heading',fontName='Helvetica-Bold',fontSize=20,leading=24,spaceAfter=10,textColor=HexColor('#183e47'))
C=canvas.Canvas(str(A/'si_front.pdf'),pagesize=A4)
W,H=A4; left=46; width=W-92
def para(text,style=body):
    global y
    p=Paragraph(text,style); _,h=p.wrap(width,700)
    assert y-h>44,(text[:90],y,h)
    p.drawOn(C,left,y-h);y-=h+style.spaceAfter
def page(title):
    global y
    C.setFont('Helvetica',9);C.setFillColor(HexColor('#50696e'));C.drawString(left,H-32,'GCB 08r8  /  Supporting information')
    y=H-57;para(title,heading)
def finish():C.showPage()

# Determine actual chapter ranges from rendered biology headings.
bio=fitz.open(A/'biology_review.pdf')
starts={}
heads={int(q.text.split()[0]):' '.join(q.text.split()) for q in b.paragraphs if q.style.name=='Heading 1' and q.text.split()[0].isdigit()}
for i,p in enumerate(bio):
    t=' '.join(p.get_text().split())
    for k,h in heads.items():
        if h in t:starts.setdefault(k,i+4)
assert len(starts)==16,starts
n=len(bio); s4=n+4; r1=n+5; e1=n+6;e2=n+7
page('Supporting information')
para('Vertical foraging flexibility can partly buffer climate exposure in breeding penguins',sub)
para('This reviewer file contains the focal physical methods, the full biological analyses (including null and exploratory tests), and the figures and table directly cited by the main paper. Separate reference populations are not pooled. Original section and exhibit identifiers are retained for traceability.')
para('Contents',sub)
for line in [
 'P1. Physical design, climate matching and source index — p. 2',
 'P2. Regional sensitivity and interpretation — p. 3',
 f'Sections 1–16. Biological analyses, Tables B1–B11 and Figures B1–B2 — pp. 4–{n+3}',
 f'Figure S4. Adjacent-layer hydrographic structure — p. {s4}',
 f'Table R1. Ross Sea depth limits and sensitivity — p. {r1}',
 f'Figures E1–E2. Repeated diving and effort standardisation — pp. {e1}–{e2}']:
    para(escape(line),small)
para('Additional evidence and reproduction',sub)
para(f'The <link href="{archive_url}" color="#176b75"><u>unabridged technical archive</u></link> contains all 76 pages of the four r6 supplements, with bookmarks: physical methods ST1 and SR results (pp. 1–30), biology (31–51), regional appendix (52–70), and extended figures (71–76). Surface context Figures E3–E4, other physical sensitivity figures, and all retained contrary results are available there, not duplicated here.',small)
para(f'<link href="{table_url}" color="#176b75"><u>Machine-readable Tables S1–S14 and experiment citations</u></link>: original TABLE_INDEX.csv links to all climate tables. S6 identifies source store versions; S7 lists experiment citations; S10 provides hydrographic contrasts; S13 and S14 contain deployment-limit sensitivity. Original source identifiers remain unchanged. The permanent DOI and final redistribution plan are pending author approval.',small)
finish()

page('P1. Climate matching and physical controls')
para('Reference population and weighting',sub)
para('The 10-km Antarctic coastal frame uses SCAR Antarctic Digital Database coastline and rock outcrops. A fixed EUMETSAT OSI SAF summer validity mask defines approximately 25-km marine sample centres; observed values do not replace model values. Of 1,722 opportunity tiles, 1,346 met full surface support across 27 CMIP6 models. The frame contains 33,711 of 34,135 candidate centres, with native mapping displacement at most 100 km. A coastal tile requires at least five centres at 2–100 km and twenty at 2–1,000 km, and at least 80% common support. Repeated mappings do not resolve independent 25-km climate fields.')
para('We compare calendar-month DJF climatologies for 1995–2014 and 2081–2100 under SSP2-4.5 and SSP5-8.5. Historical reference vectors are fixed within 2–100 km of the anchor. A joint match exists only when temperature and salinity each fall within their tolerance at the same candidate location and depth. The primary annual SD tolerance is the square root of weighted within-centre, within-calendar-month sample variance over the 20 historical years, fixed across future scenarios and depths. Centres, months, tiles and models are equally weighted within their specified hierarchy; institution and 250-km-block weighting are sensitivities.')
para('Depth support and direction',sub)
para('The regional 13-model analysis starts at the native layer nearest 30 m (25–32.21 m). Search limits are nested on the same wet-supported candidate frame. For failures at the reference layer that match above or below, recovery is classified as deeper-only, shallower-only or both. Conditional depth offsets use recovered mass only. The adjacent-layer test allows exactly one immediately shallower and deeper layer at identical horizontal centres, with offset ratio at most 1.25 and absolute offset difference at most 2 m. Six models have exactly equal 10 m offsets. These controls equalise candidate opportunity, not environmental dynamics. See technical archive ST1, pp. 1–9, and Tables S6–S10.')
para('Depth envelopes and behavioural samples',sub)
para('The common regional benchmark uses 47 Adélie time-sample q95 limits after 61-minute baseline correction, depths greater than 5 m and a 100-m cap. Chinstrap (118) and gentoo (11) records are alternatives, not species vulnerability rankings. The 25% paired radius/depth comparison uses 12 Adélie and 38 chinstrap deployments; one Adélie has no qualifying peaks and is excluded from the separate repeated-dive comparison (11 and 38). The local 23-excursion time-budget comparison is a separate CESM-HR RCP analysis (sections 15–16).')
finish()

page('P2. Regional sensitivity and interpretation')
para('Geographic and adjacent-layer controls',sub)
para('Across the 90 supported breeding tiles, the high-minus-moderate improvement from allowing deeper search stayed positive after omitting individual models (9.4–12.7 percentage points), with equal institution weights (12.5 points) and equal spatial blocks (11.4 points). The original 38 and additional 52 tiles averaged 7.9 and 14.6 points. At Biscoe and Signy all 13 models supported local and adjacent-layer comparisons. Under high emissions, conditional recovered mass was exclusively deeper at both anchors. Adjacent-only deeper versus shallower recovery represented 8.65/0% of all references at Biscoe and 13.81/0% at Signy. In the six exactly equal-offset models the contrasts were +12.67 and +3.51 points. This does not establish stronger directional asymmetry with higher emissions or independent replication across regions.')
para('Hydrographic structure (Figure S4)',sub)
para('Holding future reference-layer conditions fixed and restoring historical vertical offsets retained positive mean directional contrasts under high emissions: 8.44 versus 11.11 points regionally, 5.93 versus 8.65 at Biscoe, and 11.09 versus 13.81 at Signy. All eligible lower-layer candidates were saltier and had positive common-EOS density differences. Among selected lower-only references, cooler/saltier fractions were 99.87%, 100% and 100%. Individual density-change directions were mixed; thermal-versus-haline dominance was not universal. These are descriptions of candidate-layer availability, not proof that changing mixing caused matching.')
para('Historical comparison and limits',sub)
para('The World Ocean Atlas 2023 historical check is descriptive and sensitive to observational coverage. Among the 72.8% of references with scalar matches in both periods, the analysed-grid separated fraction increased from 6.2% in 2005–2014 to 39.0% in 2015–2022. Across 38 tiles with adequate surface statistical means, increases were 31.5 points on the full analysed grid, 13.2 when restricted to sampled cells, and 0.2 with statistical means. Depth-augmentation recovery decreased from 1.47% to 1.01% across tiles, but equal-block weighting reversed the sign; no tile had five observed cells for both variables at 30 m in all three periods. This is not independent confirmation of the future projection.')
para('Ross Sea and broader context',sub)
para('Table R1 compares local Cape Crozier dive maxima and Signy limits in a common 16-tile, three-model frame. Cape Crozier itself fails the five-centre coverage rule. The 27-model, 1,000-km surface comparison in section 14 and archive Figures E3–E4 describes context; it is not a proposed foraging radius. For all original comparisons, model/site sensitivities, source records and methodological detail see the technical archive Regional Appendix (pp. 52–70) and original physical SR results (pp. 10–18). No new estimates were made for this revision.')
finish();C.save()

# Final review supplement: keep all biological pages, selected directly cited figures,
# and original R1 in full. All other original analyses remain in bookmarked archive.
out=fitz.open();front=fitz.open(A/'si_front.pdf');out.insert_pdf(front)
out.insert_pdf(bio)
for source,page_idx in [('physical_supplement',21),('regional_appendix',18),('extended_figures',1),('extended_figures',2)]:
    x=fitz.open(f'mina_GCB_{source}.pdf');out.insert_pdf(x,from_page=page_idx,to_page=page_idx)
assert len(out)==n+7
toc=[[1,'Contents',1],[1,'P1. Climate matching and physical controls',2],[1,'P2. Regional sensitivity and interpretation',3],[1,'Biological analyses (sections 1–16)',4]]
for k,pg in sorted(starts.items()):
    if k in {1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16}:toc.append([2,f'Section {k}',pg])
toc.extend([[1,'Figure S4. Adjacent-layer hydrographic structure',s4],[1,'Table R1. Ross Sea comparison',r1],[1,'Figure E1. Repeated depths',e1],[1,'Figure E2. Effort standardisation',e2]])
out.set_toc(toc)
for i,p in enumerate(out):
    p.insert_text((p.rect.width-90,p.rect.height-18),f'SI | {i+1} / {len(out)}',fontsize=8,color=(.25,.39,.42))
out.set_metadata({'title':'GCB-08r8 Supporting Information','subject':'Compact reviewer supplement; full original results in technical archive'})
out.save(S/'mina_GCB_supporting_information.pdf',garbage=4,deflate=True)

# Cross-reference and evidence gate
full=' '.join(p.get_text() for p in fitz.open(S/'mina_GCB_supporting_information.pdf'))
for term in ['Table B1','Table B2','Table B3','Table B4','Table B5','Table B6','Table B7','Table B8','Table B9','Table B10','Table B11','Table R1','Figure S4','Figure E1','Figure E2','407','380','36.4%','8.2%','153.63','0.25°']:
    assert term in full,term
man=' '.join(q.text for q in Document(S/'mina_GCB_manuscript.docx').paragraphs)
assert 'by 25% (12 deployments)' in man and 'using 12 Adélie paired deployments' in man
assert '12 Adélie paired-limit deployments' in man
for v in ['36.4%','8.2%','17.7%','13.5%','154 min','3.9','6.0']:assert v in man,v
manifest={'source':'GCB-08r6 artifact 17520688102','original_pages':76,'reviewer_pages':len(out),'archive_pages':len(archive),'bio_pages':n,'manuscript_pages':len(fitz.open(S/'mina_GCB_manuscript.pdf')),'cover_pages':len(fitz.open(S/'mina_GCB_cover_letter.pdf')),'submission_files':sorted(x.name for x in S.iterdir()),'technical_archive':'reproduction/mina_GCB_technical_archive.pdf','label_only_changed_pixels':label_pixels,'changes':['Figure 2 panels a–d and Figure 4 panels a–d harmonised; non-label image pixels unchanged.','Six cover-letter responses retained; suggested referees separate.','Denominator label corrected: 12 paired-limit Adélie deployments; 11 repeated-dive deployments; all numerical estimates unchanged.','Physical and regional methods summarised; full original sensitivity evidence preserved in archive.','Original climate table index retained; not redistributed pending author permission.']}
Path('SI_MANIFEST.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(manifest,indent=2))
