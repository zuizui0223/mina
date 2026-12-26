from pathlib import Path
from docx import Document
import sys, re, fitz, zipfile, hashlib
a,b=map(Path,sys.argv[1:3])
def doc(z,n='manuscript'):return Document(z/f'submission/mina_GCB_{n}.docx')
x,y=doc(a),doc(b)
assert x.paragraphs[0].text==y.paragraphs[0].text
assert 180<=len(y.paragraphs[4].text.split())<=300
assert len(y.paragraphs)==len(x.paragraphs)+1
yp=[p.text for p in y.paragraphs if not p.text.startswith('Conroy, J. A.,')]
changed={4,7,8,9,10,11,12,64,65,66,70,72,73}
for i,p in enumerate(x.paragraphs):
    if i not in changed:assert p.text==yp[i],i
assert 'Conroy et al. (2026)' in yp[10] and 'Conroy et al. (2026)' in yp[70]
assert sum('10.1111/gcb.71249' in p.text for p in y.paragraphs)==1
assert all(len(p.text.split())<=50 for p in doc(b,'cover_letter').paragraphs[3::2])
for p in (a/'reproduction').rglob('*'):
    if p.is_file(): assert p.read_bytes()==(b/p.relative_to(a)).read_bytes(),p
for z in (a,b):
    with zipfile.ZipFile(z/'submission/mina_GCB_manuscript.docx') as f:
        media={n:hashlib.sha256(f.read(n)).hexdigest() for n in f.namelist() if n.startswith('word/media/')}
    if z==a:orig=media
    else:assert orig==media
s,t=[fitz.open(z/'submission/mina_GCB_supporting_information.pdf') for z in (a,b)]
assert len(s)==len(t)==34
def norm(p):return sorted(v.strip() for v in re.sub(r'GCB-08r(?:15|16)','GCB-X',p.get_text()).splitlines() if v.strip())
for i in range(34):assert norm(s[i])==norm(t[i]),i
if len(sys.argv)>3:
    m=fitz.open(b/'submission/mina_GCB_manuscript.pdf')
    body=' '.join(' '.join(p.get_text().split()) for p in m)
    assert 'Conroy et al. (2026)' in body and '10.1111/gcb.71249' in body
    assert '32.5 minutes' in body and '99.9%' in body and '154 minutes' in body
    assert '28 of 34' in body and '111 of 150' in body
    assert len(fitz.open(b/'submission/mina_GCB_cover_letter.pdf'))>=1
    print('Manuscript pages:',len(m))
print('PASS: all non-target paragraphs, all methods/results, all four figure images and captions, existing reproduction files, SI text and 34 pages preserved; abstract and submission answers within limits.')
