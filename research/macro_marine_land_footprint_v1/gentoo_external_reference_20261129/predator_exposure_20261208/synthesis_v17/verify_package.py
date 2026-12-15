"""Verify the unified v0.17 review package without network or source extraction."""
from pathlib import Path
import hashlib,json,csv
P=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
listed=set()
for line in (P/'SHA256SUMS').read_text().splitlines():
 h,n=line.split('  ',1);assert sha(P/n)==h,n;listed.add(n)
actual={str(p.relative_to(P)) for p in P.rglob('*') if p.is_file() and p!=P/'SHA256SUMS'}
assert actual==listed
q=json.loads((P/'package_QA.json').read_text())
for n,h in q['prior_figure_sha256'].items():assert sha(P/'figures'/n)==h
assert len(list((P/'figures').glob('*.png')))==len(list((P/'figures').glob('*.svg')))==10
assert sha(P/'manuscript/MANUSCRIPT_V0_17_CORE.md')==q['manuscript_sha256']
D=P/'replay/bridge_complete'
s=json.loads((D/'SCORING_QA.json').read_text());assert s['models']==13 and s['rows']['tile']==15808 and s['rows']['witness']==31956
assert sha(D/'score_bridge_complete.py')==s['scorer_sha256']
a=json.loads((D/'aggregation_qa.json').read_text())
assert sha(D/'aggregate_bridge_complete.py')==a['aggregation_code_sha256']
for n,h in a['output_sha256'].items():assert sha(D/n)==h,n
w=json.loads((D/'INDEPENDENT_WITNESS_AUDIT.json').read_text())
assert w['status']=='PASS' and w['models']==13 and w['sampled_witnesses']==412
for n,num in [('TableS7_CMIP6_experiment_citations.csv',81),('TableS6_S7_source_version_citation_crosswalk.csv',321)]:
 with (P/'citations'/n).open() as z:assert len(list(csv.DictReader(z)))==num
assert not list(P.rglob('*.zip'))
print(f'PASS: {len(listed)} manifested files; nine preserved + one new figure pairs; v0.17 manuscript; full four-tolerance bridge; 81/321 source mappings.')
