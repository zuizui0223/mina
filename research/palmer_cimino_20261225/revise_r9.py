from pathlib import Path
from copy import deepcopy
import hashlib, json, sys
from docx import Document
from docx.text.paragraph import Paragraph

root=Path(sys.argv[1])
sub=root/'submission'
main=sub/'mina_GCB_manuscript.docx'
cover=sub/'mina_GCB_cover_letter.docx'
def exact(d, phrase):
    found=[p for p in d.paragraphs if p.text.startswith(phrase)]
    assert len(found)==1,(phrase,len(found))
    return found[0]
def replace_single(p, text):
    assert len(p.runs)==1
    p.runs[0].text=text
def header(d):
    seen=set()
    for sec in d.sections:
        for p in sec.header.paragraphs:
            if p._p in seen: continue
            seen.add(p._p)
            for r in p.runs:
                r.text=r.text.replace('08r8','08r9').replace('22 DEC 2026','25 DEC 2026')

d=Document(main)
p=exact(d,'The open question is what penguins follow through the water column.')
original=p.text
needle='Prey could move with a water mass, concentrate along a boundary or cross it.'
assert original.count(needle)==1
sentence=' Near Palmer, gentoo penguins used a broader range of breeding schedules and foraging depths than Adélie penguins (Cimino et al., 2026), documenting the kind of behavioural flexibility that could mediate climate exposure.'
replace_single(p,original.replace(needle,needle+sentence))
ref=exact(d,'Clewlow, H. L.')
new=deepcopy(ref._p)
ref._p.addprevious(new)
q=Paragraph(new,ref._parent)
replace_single(q,'Cimino, M. A., Benoit-Bird, K. J., Waluk, C. M., Fraser, W., & Moline, M. A. (2026). Niche width impacts phenological match-mismatch of sister species in a changing climate. Limnology and Oceanography, 71, e70565. https://doi.org/10.1002/lno.70565')
header(d)
d.save(main)
d=Document(cover)
p=exact(d,'Rizzi et al. (2026), 3D climate velocity;')
replace_single(p,'Cimino et al. (2026), penguin niche breadth and prey mismatch; Rizzi et al. (2026), 3D climate velocity; Krumhardt et al. (2026), emergent Antarctic climate signals. Full citations are in the manuscript.')
header(d)
d.save(cover)
d=Document(main)
assert sum('Cimino et al., 2026' in p.text for p in d.paragraphs)==1
assert sum('10.1002/lno.70565' in p.text for p in d.paragraphs)==1
assert any('08r9' in p.text for s in d.sections for p in s.header.paragraphs)
assert any('08r9' in p.text for s in Document(cover).sections for p in s.header.paragraphs)
(root/'CIMINO_REVISION.json').write_text(json.dumps({'base':'GCB-08r8','new':'GCB-08r9','discussion_before':original,'discussion_after':original.replace(needle,needle+sentence),'citation':'10.1002/lno.70565','source_status':'Research-group summary verified; full article not verified','new_results':False,'unchanged':'All figures, numerical results, original SI and reproduction files'},indent=2,ensure_ascii=False)+'\n')
