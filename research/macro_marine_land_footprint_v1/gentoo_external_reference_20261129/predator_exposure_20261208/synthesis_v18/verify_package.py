"""Verify the v0.18 author-review package without network or scientific recomputation."""
from pathlib import Path
import hashlib
import csv
import json
import re

P=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
listed=set()
for line in (P/'SHA256SUMS').read_text().splitlines():
    h,n=line.split('  ',1)
    assert sha(P/n)==h,n
    listed.add(n)
actual={str(p.relative_to(P)) for p in P.rglob('*') if p.is_file() and p!=P/'SHA256SUMS'}
assert actual==listed,{'extra':sorted(actual-listed),'missing':sorted(listed-actual)}
q=json.loads((P/'package_QA.json').read_text())
for name,digest in q['preserved_scientific_sha256'].items():
    assert sha(P/name)==digest,name
for name,digest in q['current_figure_sha256'].items():
    assert sha(P/'figures'/name)==digest,name
assert len(list((P/'figures').glob('*.png')))==len(list((P/'figures').glob('*.svg')))==10
for name,digest in q['document_sha256'].items():
    assert sha(P/'documents'/name)==digest,name
m=P/'manuscript/MANUSCRIPT_V0_18_CORE.md'
s=P/'manuscript/SUPPORTING_INFORMATION_V0_18.md'
assert sha(m)==q['main_sha256'] and sha(s)==q['supplement_sha256']
old=(P/'manuscript/MANUSCRIPT_V0_17_CORE.md').read_text()
new=m.read_text()
abstract=lambda t:t.split('## Abstract\n',1)[1].split('\n\nKeywords:',1)[0].strip()
assert abstract(old)==abstract(new) and len(abstract(new).split())==233
assert old.splitlines()[0]==new.splitlines()[0]
for n,num in [('TableS7_CMIP6_experiment_citations.csv',81),('TableS6_S7_source_version_citation_crosswalk.csv',321)]:
    with (P/'citations'/n).open() as f:assert len(list(csv.DictReader(f)))==num
with (P/'TABLE_INDEX.csv').open() as f:
    rows=list(csv.DictReader(f))
assert {x['table'] for x in rows}=={'Table1',*[f'S{i}' for i in range(1,12)]}
for row in rows:assert (P/row['path']).is_file(),row
assert not list(P.rglob('*.zip'))
assert q['new_scientific_analysis'] is False
assert q['visual_pages_reviewed']==46
print(f'PASS: {len(listed)} manifested files; preserved scientific inputs/outputs; 10 figure pairs; 4 document files; 46 reviewed pages; 81/321 source mappings.')
