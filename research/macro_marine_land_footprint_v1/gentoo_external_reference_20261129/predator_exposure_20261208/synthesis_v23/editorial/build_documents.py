"""Create editable review documents without modifying the scientific sources."""
from pathlib import Path
import argparse
import re
import math
import json
import hashlib

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PKG = HERE.parent if HERE.name == 'editorial' else ROOT / 'deliverables/mina_v023_core_author_review'
OUT = PKG / 'documents'
OUT.mkdir(exist_ok=True)
FONT = 'Times New Roman'

def normalise(text):
    return text.translate(str.maketrans({'\u2010':'-', '\u2011':'-', '\u2012':'-', '\u2013':'-', '\u2014':'-', '\u2212':'-', '\u00a0':' '}))

def add_runs(paragraph, text):
    text = normalise(text)
    # Preserve visible URLs and author-year references; native formatting for emphasis.
    tokens = re.split(r'(\*\*.*?\*\*|(?<!\*)\*[^*]+\*(?!\*)|`[^`]+`)', text)
    for t in tokens:
        if not t:
            continue
        bold = t.startswith('**') and t.endswith('**')
        ital = t.startswith('*') and t.endswith('*') and not bold
        mono = t.startswith('`') and t.endswith('`')
        value = t[2:-2] if bold else t[1:-1] if ital or mono else t
        # Markdown links become human-readable label + URL. Main/SI mostly use bare DOIs.
        value = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1 (\2)', value)
        run = paragraph.add_run(value)
        run.bold = bold
        run.italic = ital
        if mono:
            run.font.name = 'Liberation Mono'
            run.font.size = Pt(10)

def style_doc(doc, label):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
    sec.header_distance = sec.footer_distance = Inches(.45)
    styles = doc.styles
    for name in ['Normal', 'Title', 'Heading 1', 'Heading 2', 'Heading 3', 'Caption', 'Footer', 'Header']:
        st = styles[name]
        st.font.name = FONT
        st.font.color.rgb = RGBColor(0,0,0)
        st._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), 'Noto Serif CJK JP')
    body = styles['Normal']
    body.font.size = Pt(12)
    body.paragraph_format.line_spacing = 1.1
    body.paragraph_format.space_before = Pt(0)
    body.paragraph_format.space_after = Pt(6)
    body.paragraph_format.widow_control = True
    for name, size, before, after in [('Title',18,0,12),('Heading 1',15,12,8),('Heading 2',12.5,10,5),('Heading 3',12,8,4)]:
        st = styles[name]
        st.font.size = Pt(size)
        st.font.bold = True
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.keep_together = True
    for border in styles['Title']._element.xpath('./w:pPr/w:pBdr/w:bottom'):
        border.set(qn('w:val'),'nil')
    styles['Caption'].font.size = Pt(10.5)
    styles['Caption'].paragraph_format.line_spacing = 1.05
    styles['Caption'].paragraph_format.space_after = Pt(0)
    styles['Caption'].paragraph_format.keep_together = True
    for name in ['Header','Footer']:
        styles[name].font.size = Pt(9)
    h = sec.header.paragraphs[0]
    h.text = label
    h.paragraph_format.space_after = Pt(0)
    f = sec.footer.paragraphs[0]
    f.alignment = WD_ALIGN_PARAGRAPH.LEFT
    f.add_run('Author-review draft | 16 December 2026')
    tab = OxmlElement('w:ptab')
    for k,v in [('alignment','right'),('relativeTo','margin'),('leader','none')]:
        tab.set(qn('w:'+k),v)
    f.add_run()._r.append(tab)
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'),'PAGE')
    f._p.append(field)
    doc.core_properties.title = label
    doc.core_properties.subject = 'Author review with paired scenario analysis'
    doc.core_properties.author = ''
    doc.core_properties.keywords = 'Antarctic seabirds; climate analogues; temperature; salinity; v0.23'

def make_table(doc, lines):
    rows = [[v.strip() for v in line.strip().strip('|').split('|')] for line in lines]
    rows = [r for r in rows if not all(re.fullmatch(r':?-+:?',x.replace(' ','')) for x in r)]
    cols = len(rows[0])
    tab = doc.add_table(rows=1, cols=cols)
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    tab.style = 'Table Grid'
    tab.autofit = False
    widths = [1.14,1.53,1.43,2.40] if cols == 4 else [6.5/cols]*cols
    for j,w in enumerate(widths):
        tab.columns[j].width = Inches(w)
    for i,row in enumerate(rows):
        cells = tab.rows[0].cells if i == 0 else tab.add_row().cells
        for j,text in enumerate(row):
            cells[j].width = Inches(widths[j])
            cells[j].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = cells[j].paragraphs[0]
            add_runs(p,text)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.line_spacing = 1.0
            for r in p.runs:
                r.font.size = Pt(10)
                if i == 0: r.bold = True
            tcPr = cells[j]._tc.get_or_add_tcPr()
            margins = OxmlElement('w:tcMar')
            for edge in ['top','left','bottom','right']:
                el = OxmlElement('w:'+edge); el.set(qn('w:w'),'75'); el.set(qn('w:type'),'dxa'); margins.append(el)
            tcPr.append(margins)
        trPr = tab.rows[i]._tr.get_or_add_trPr()
        trPr.append(OxmlElement('w:cantSplit'))
        if i == 0:
            trPr.append(OxmlElement('w:tblHeader'))
    return tab

def figure_page(doc, block, first=False):
    m = re.match(r'\*\*(?:Supplementary )?Figure (S?\d+)\.',block)
    assert m, block[:50]
    number = m.group(1)
    pth = PKG / 'figures' / ('Figure'+number+'.png')
    if not first:
        doc.add_page_break()
    doc.add_heading('Figure '+number,level=1)
    w,h = Image.open(pth).size
    cap = re.sub(r'^\*\*(?:Supplementary )?Figure S?\d+\.\*\*\s*','',block)
    chars = len(re.sub(r'[*`]', '', normalise(cap)))
    # Use a conservative estimate; keep each complete caption with the image.
    estimated_lines = math.ceil(chars/100)
    caption_inches = estimated_lines*11.03/72 + .10
    max_h = min(6.4,8.0-caption_inches)
    draw_w = min(6.5,max_h*w/h)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.font.size = Pt(1)
    run.add_picture(str(pth),width=Inches(draw_w))
    caption = doc.add_paragraph(style='Caption')
    add_runs(caption,block)
    return {'figure':number,'image':str(pth.relative_to(PKG)),'width_inches':round(draw_w,3),
            'height_inches':round(draw_w*h/w,3),'caption_estimated_lines':estimated_lines}

def convert(src, dest, label, supplement=False):
    doc = Document()
    style_doc(doc,label)
    source = src.read_text()
    source = re.sub(r'(?m)^(#{1,6} [^\n]+)\n(?!\n)',r'\1\n\n',source)
    blocks = [p.strip() for p in re.split(r'\n\s*\n',source) if p.strip()]
    figures=[]
    refmode=False
    in_figure_section=False
    for block in blocks:
        if block.startswith('## Figure legends') or block.startswith('## Supplementary figure legends'):
            in_figure_section=True
            doc.add_page_break()
            continue
        if in_figure_section and re.match(r'\*\*(?:Supplementary )?Figure S?\d+\.',block):
            figures.append(figure_page(doc,block,first=len(figures)==0))
            continue
        if block.startswith('## ') and in_figure_section:
            doc.add_page_break()
            in_figure_section=False
        if block.startswith('|'):
            make_table(doc,block.splitlines());continue
        if block.startswith('# '):
            p=doc.add_paragraph(style='Title');add_runs(p,block[2:]);continue
        if block.startswith('### '):
            p=doc.add_heading('',level=2);add_runs(p,block[4:]);continue
        if block.startswith('## '):
            heading=block[3:]
            if heading == 'Introduction':doc.add_page_break()
            if heading == 'References':doc.add_page_break();refmode=True
            else:refmode=False
            p=doc.add_heading('',level=1);add_runs(p,heading);continue
        if block.startswith('**Table 1.'):
            p=doc.add_paragraph();add_runs(p,block)
            p.paragraph_format.keep_with_next=True;continue
        # Hard line breaks in mathematical definitions are meaningful, not headings.
        p=doc.add_paragraph()
        add_runs(p,block)
        if refmode:
            p.paragraph_format.left_indent=Inches(.25)
            p.paragraph_format.first_line_indent=Inches(-.25)
            p.paragraph_format.line_spacing=1.0
            for r in p.runs:r.font.size=Pt(11)
        if block.startswith('Running title:') or block.startswith('**Author-review'):
            for r in p.runs:r.font.size=Pt(10.5)
    assert len(figures) == (8 if supplement else 5), (str(src), figures)
    doc.save(dest)
    return {'source':str(src.relative_to(PKG)),'output':str(dest.relative_to(PKG)),'figures':figures,
            'docx_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),
            'paragraphs':len(doc.paragraphs),'tables':len(doc.tables)}

parser=argparse.ArgumentParser()
parser.add_argument('--only',choices=['main','supp','all'],default='all')
args=parser.parse_args()
receipt=HERE/'DOCUMENT_BUILD.json'
previous=json.loads(receipt.read_text()) if receipt.exists() else []
results=[]
if args.only in ['main','all']:
    results.append(convert(PKG/'manuscript/MANUSCRIPT_V0_23_CORE.md', OUT/'mina_v023_manuscript.docx',
                           'Familiar ocean conditions | Main manuscript v0.23'))
else:
    results.extend(x for x in previous if x['output'].endswith('/mina_v023_manuscript.docx'))
if args.only in ['supp','all']:
    results.append(convert(PKG/'manuscript/SUPPORTING_INFORMATION_V0_23.md', OUT/'mina_v023_supporting_information.docx',
                           'Familiar ocean conditions | Supporting Information v0.23',True))
else:
    results.extend(x for x in previous if x['output'].endswith('/mina_v023_supporting_information.docx'))
receipt.write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
