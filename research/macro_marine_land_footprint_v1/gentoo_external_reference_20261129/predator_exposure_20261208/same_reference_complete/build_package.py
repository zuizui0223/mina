"""Build the unified v0.17 review package from preserved v0.16 and this diagnostic."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,sys,zipfile

P=Path(__file__).resolve().parent
ROOT=P.parents[1]
DEL=ROOT/'deliverables'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--scientific-commit',required=True)
    ap.add_argument('--prepare-only',action='store_true');args=ap.parse_args()
    assert len(args.scientific_commit)==40
    previous=DEL/'mina_v016_core_author_review'
    out=DEL/'mina_v017_core_author_review'
    assert not out.exists(), 'Refuse to overwrite an existing prepared package.'
    shutil.copytree(previous,out,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    prov=out/'provenance';prov.mkdir(exist_ok=True)
    for name in ['package_QA.json','figure_replay_QA.json','MANUSCRIPT_QA.json','CURRENT_STATE.md','README.md']:
        shutil.copy2(out/name,prov/('v016_'+name))
    target=out/'replay/bridge_complete'
    shutil.copytree(P,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.log'))
    shutil.copy2(P/'MANUSCRIPT_V0_17_CORE.md',out/'manuscript/MANUSCRIPT_V0_17_CORE.md')
    for name in ['SUPERVISOR_BRIEF_JA.md','MANUSCRIPT_QA.json','CURRENT_STATE.md']:
        shutil.copy2(P/name,out/name)
    for ext in ['png','svg','pdf']:
        shutil.copy2(P/('FigureS5_bridge_complete.'+ext),out/'figures'/('FigureS5.'+ext))
    shutil.copy2(P/'TableS11_shallow_complete.csv',out/'tables/TableS11_shallow_complete.csv')
    (out/'SCIENTIFIC_SNAPSHOT_COMMIT.txt').write_text(args.scientific_commit+'\n')
    (out/'EDITORIAL_SNAPSHOT_COMMIT.txt').write_text(args.scientific_commit+'\n')
    (out/'README.md').write_text('''# mina v0.17 — complete core author-review package

The paper keeps its main conclusion: future warming separates familiar surface conditions, while joint temperature–salinity matches can reappear deeper near Antarctic penguin colonies. This version completes the same-reference bridge across all four existing tolerances and describes the exact matching cell.

## Read first

1. `manuscript/MANUSCRIPT_V0_17_CORE.md`: current main text; title and 233-word abstract unchanged, main text 7,921 words including headings.
2. `SUPERVISOR_BRIEF_JA.md`: Japanese results and current-state summary.
3. `replay/bridge_complete/RESULT.md`: complete new results, exact denominators, model sensitivity and limitations.
4. `figures/FigureS5.png` and `tables/TableS11_shallow_complete.csv`: new four-panel figure and full shallow-reference sensitivity grid.
5. `CURRENT_STATE.md`: completed objective and remaining scope.

## What is preserved and added

All five main figures and four earlier supplemental figure pairs are byte-identical to v0.16. All previous Results paragraphs and nine legends are retained verbatim. Figure S5 and Table S11 complete the bridge. The earlier v0.16 manuscript, diagnostic and provenance remain in the bundle for traceability. Source citation/version mappings remain 81 experiment citations and 321 source-version entries.

The new bridge has 15,808 tile rows, 416 model rows, 96 weighted summaries and 31,956 selected-query/month events, with original query multiplicity and exact input pins. All four tolerances, both radii, both reference layers and both scenarios are retained, including zero-split and undefined conditional cases. Same-cell vertical differences describe the selected matches; they are not causal mechanisms or organismal outcomes.

## Reproduce and verify

`python verify_package.py` verifies the manifest, preserved figures, current manuscript and diagnostic receipts. `python replay_figures.py` renders all ten figure pairs from supplied derived data in temporary directories and compares the PNG pixels. This is a figure replay, not a new raw-climate score run. Its numerical table copies are equivalent but may be serialized again; run before final manifest verification only in a disposable extraction if preserving every packaged byte matters.

To reproduce the new climate diagnostic, enter `replay/bridge_complete/` and follow its README. Exact original archived climate inputs are required separately; no raw animal locations are supplied. The preserved input ZIP is `mina_v011_climate_replay_inputs.zip`, SHA256 `b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876`.

The core scope/reference audits and source-use qualifications are retained. This is an author-review candidate; author declarations and a permanent public deposit are unfinished. No merge or submission is implied.
''')
    p=out/'replay_figures.py';txt=p.read_text()
    txt=txt.replace('Render the eight retained figures','Render the ten retained/new figures')
    txt=txt.replace("('bridge','render_bridge.py',{'FigureS5_bridge':'FigureS3'})]",
        "('bridge','render_bridge.py',{'FigureS5_bridge':'FigureS3'}),('adjacent_density','render_adjacent_density.py',{'FigureS4_adjacent_structure':'FigureS4'}),('bridge_complete','render_bridge_complete.py',{'FigureS5_bridge_complete':'FigureS5'})]")
    txt=txt.replace("==q['svg_created']==8","==q['svg_created']==10")
    p.write_text(txt)
    verifier='''"""Verify the unified v0.17 review package without network or source extraction."""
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
'''
    (out/'verify_package.py').write_text(verifier)
    priorfig={f.name:sha(f) for f in sorted((previous/'figures').glob('*')) if f.suffix in ['.png','.svg']}
    assert len(priorfig)==18
    qa={'version':'v0.17','scientific_commit':args.scientific_commit,
        'previous_zip_sha256':sha(DEL/'mina_v016_core_author_review.zip'),
        'prior_figure_sha256':priorfig,'manuscript_sha256':sha(out/'manuscript/MANUSCRIPT_V0_17_CORE.md'),
        'new_figure':'S5','new_table':'S11','scope':'Original climate inputs separate; complete derived bridge and core author-review contents.'}
    (out/'package_QA.json').write_text(json.dumps(qa,indent=2)+'\n')
    if args.prepare_only:
        print(out);return
    finalize(out)

def finalize(out):
    # Ten-figure render integration is run before finalizing the immutable manifest.
    paths=sorted(p for p in out.rglob('*') if p.is_file() and p!=out/'SHA256SUMS')
    (out/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(out))+'\n' for p in paths))
    subprocess.run([sys.executable,str(out/'verify_package.py')],check=True)
    zip_path=out.with_suffix('.zip')
    with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file():z.write(p,str(p.relative_to(out.parent)))
    with zipfile.ZipFile(zip_path) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(paths)+1
    for source,name in [('MANUSCRIPT_V0_17_CORE.md','mina_v017_manuscript.md'),
                        ('SUPERVISOR_BRIEF_JA.md','mina_v017_summary_ja.md'),
                        ('FigureS5_bridge_complete.png','mina_v017_FigureS5.png')]:
        shutil.copyfile(P/source,DEL/name)
    receipt={'file':zip_path.name,'sha256':sha(zip_path),'bytes':zip_path.stat().st_size,
             'zip_members':len(paths)+1,'manifested_files':len(paths),
             'scientific_commit':(out/'SCIENTIFIC_SNAPSHOT_COMMIT.txt').read_text().strip(),
             'status':'PASS'}
    (DEL/'mina_v017_PACKAGE_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
