"""Build directional v0.6 review from exact v0.5 aggregate/figure source.
Usage: python build_directional_review_v06.py SOURCE_DIR V05.zip OUTDIR
No new native fields or outcome fitting; preserve prior evidence and figure bytes.
"""
import hashlib, json, re, shutil, subprocess, sys, zipfile
from pathlib import Path
import pandas as pd

PIN='6be004ea26f81f87cd0c39bbfc0e1ecb783a619d2669539e28b0ddb8c5d146e4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def section(s,a,b):return s.split(a,1)[1].split(b,1)[0]
def main():
    src,v05,out=map(Path,sys.argv[1:]);assert not out.exists()
    assert sha(v05)==PIN
    with zipfile.ZipFile(v05) as z:
        assert z.testzip() is None
        for line in z.read('SHA256SUMS').decode().splitlines():
            h,n=line.split(maxsplit=1);assert hashlib.sha256(z.read(n.strip().removeprefix('./'))).hexdigest()==h,n
        z.extractall(out)
    old=out/'prior_v05';old.mkdir()
    for n in ['GCB_ADVISOR_BRIEF_v05_JA.md','GCB_FIGURE_LEGENDS_DIRECTIONAL_v05.md','GCB_INTERNAL_REVIEW_GATE_v05.md','GCB_MAIN_TEXT_DIRECTIONAL_v05.md','GCB_MAIN_TEXT_DIRECTIONAL_v05_REVIEW.md','README.md','SHA256SUMS','review_qa_v05.json','ARTICLE_REFERENCES.md']:
        (out/n).rename(old/n)
    old_figs={p.name:sha(p) for p in (out/'figures').iterdir() if p.is_file()}
    mapping={'Figure_4_regional':'Figure_S5_regional','Figure_S5_regional_recoverability':'Figure_4_regional_recoverability'}
    for a,b in mapping.items():
        for ext in ['.svg','.png']:
            (out/'figures'/(a+ext)).rename(out/'figures'/(b+ext))
    for n,h in old_figs.items():
        p=Path(n);dest=mapping.get(p.stem,p.stem)+p.suffix
        assert sha(out/'figures'/dest)==h
    assert len(list((out/'figures').glob('*.png')))==len(list((out/'figures').glob('*.svg')))==9
    names=['GCB_MAIN_TEXT_DIRECTIONAL_v06.md','GCB_FIGURE_LEGENDS_DIRECTIONAL_v06.md','GCB_DIRECTIONAL_V06_FIGURE_MAP.md','GCB_ADVERSARIAL_REVIEW_20261205.md','GCB_ADVISOR_BRIEF_v06_JA.md','GCB_INTERNAL_REVIEW_GATE_DIRECTIONAL_v06.md','build_directional_review_v06.py','review_influence.py']
    for n in names:shutil.copy2(src/n,out/n)
    dest=out/'aggregate_replay'/'review_influence'
    subprocess.run([sys.executable,str(src/'review_influence.py'),str(v05),str(dest)],check=True)
    a=pd.read_csv(dest/'influence_omissions.csv')
    base=a[a.audit=='baseline'].set_index('metric').value_pp
    om=a[~a.audit.isin(['baseline','block_baseline'])]
    assert len(a)==371 and len(om)==357
    assert ((om.value_pp*om.metric.map(base))>0).all()
    oldtxt=(old/'GCB_MAIN_TEXT_DIRECTIONAL_v05.md').read_text()
    newtxt=(out/'GCB_MAIN_TEXT_DIRECTIONAL_v06.md').read_text()
    newres=section(newtxt,'## Results','## Discussion')
    newres,added=newres.split('All five supported signed-class contrasts and both regional cross-budget contrasts retained their original directions',1)
    added,tail=added.split('### Ancillary checks do not establish biological response transfer',1)
    newres+='### Ancillary checks do not establish biological response transfer'+tail
    oldres=section(oldtxt,'## Results','## Discussion')
    def nums(s):
        s=re.sub(r'Figs\. S?\d+[a-z]? and S?\d+[a-z]?','Figs. N and N',s)
        s=re.sub(r'Fig\. S?\d+[a-z]?','Fig. N',s)
        return sorted(re.findall(r'[-−+]?\d+(?:[.,]\d+)*',s))
    assert nums(newres)==nums(oldres),'Previous Results numbers changed'
    for audit,lo,hi in [('institution_omit',30.23,40.95),('model_omit',33.04,40.52),('block_omit',28.97,41.24)]:
        s=a[(a.metric=='sst_upper__sss_lower')&(a.audit==audit)].value_pp
        assert abs(s.min()-lo)<.011 and abs(s.max()-hi)<.011
    for region,lo,hi in [('AP',13.38,22.93),('Ross',-16.59,-8.38)]:
        s=a[(a.metric=='cross_budget_'+region)&(a.audit=='block_omit')].value_pp
        assert abs(s.min()-lo)<.011 and abs(s.max()-hi)<.011
    # Full inherited bibliographies plus four DOI-verified additions.
    refs=(old/'ARTICLE_REFERENCES.md').read_text()
    refs=re.sub(r'\s*<i>(.*?)</i>\s*',r' \1 ',refs,flags=re.S)
    added_refs=[l[2:] for l in newtxt.splitlines() if l.startswith(('- Ford,','- Watanabe,','- Petsas,','- Sanz-Martín,'))]
    assert len(added_refs)==4
    entries=[s.strip() for s in refs.split('\n\n')[1:] if s.strip()]+added_refs
    assert all('https://doi.org/' in s for s in entries)
    doilist=[re.search(r'https://doi\.org/(\S+)',s).group(1).lower() for s in entries]
    assert len(doilist)==len(set(doilist))
    entries.sort(key=lambda s:s.casefold())
    refs='# Article references\n\n'+'\n\n'.join(entries)+'\n'
    (out/'ARTICLE_REFERENCES.md').write_text(refs)
    # Preserve v0.5 full dataset text including regional code DOI; not fabricated editions.
    prior_read=(old/'GCB_MAIN_TEXT_DIRECTIONAL_v05_REVIEW.md').read_text()
    datasets='## Dataset references'+prior_read.split('## Dataset references',1)[1]
    body=newtxt.split('## Reference integration',1)[0].rstrip()
    (out/'GCB_MAIN_TEXT_DIRECTIONAL_v06_REVIEW.md').write_text(body+'\n\n## References\n\n'+'\n\n'.join(entries)+'\n\n'+datasets)
    leg=(out/'GCB_FIGURE_LEGENDS_DIRECTIONAL_v06.md').read_text()
    assert re.findall(r'^\*\*Figure (S?\d+)\.',leg,re.M)==['1','2','3','4','S1','S2','S3','S4','S5']
    receipt={'status':'INTERNAL_AUTHOR_REVIEW_HOLD','source_v05_artifact':15839368407,'source_v05_sha256':PIN,'figure_pairs':9,'all_figure_bytes_inherited':True,'figure_swap':mapping,'prior_results_numbers_unchanged':True,'influence_rows':len(a),'omission_rows':len(om),'all_omission_directions_retained':True,'article_reference_count':len(entries),'limits':'Physical exposure; no biological validation, source-rights clearance, external release or submission.'}
    (out/'review_qa_directional_v06.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (out/'README.md').write_text('# Directional GCB v0.6 — internal author review\n\nRead the v0.6 review Markdown and corresponding figure legends. Main Figure 4 now presents regional recoverability; supplementary S5 shows the sea-ice comparison. Figures are byte-identical to v0.5 under the new numbering. Source figure tables retain their original names; consult the figure map. Japanese advisor brief, reviewer audit, all previous numerical tables and reproducible influence analysis are included. Source permissions, durable reviewer access, authorship and submission decisions remain open. No biological-response validation. Prior manuscript versions retained; do not submit or release externally without author clearance.\n')
    files=sorted(x for x in out.rglob('*') if x.is_file() and x!=out/'SHA256SUMS')
    (out/'SHA256SUMS').write_text(''.join(f'{sha(x)}  {x.relative_to(out).as_posix()}\n' for x in files))
    print('GCB_DIRECTIONAL_V06_REVIEW',json.dumps(receipt),flush=True)
if __name__=='__main__':main()
