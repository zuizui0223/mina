"""Build the v0.5 internal source review from frozen v0.4 and verified aggregate artifacts.
Usage: python build_directional_review_v05.py SOURCE_DIR V04.zip SHARD0.zip SHARD1.zip SHARD2.zip PATTERN.zip OUTDIR
No new climate field extraction or biological fitting. Figures 1–4 and S1–S4 unchanged.
"""
import hashlib, json, re, shutil, subprocess, sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PINS = {
    'v04':'f8a2640a42ed086c905ee1174f98fe63e06daa3a827295651037dc095f6ee471',
    'pattern':'13e23b01a27736dd900b073aee996ab6f3f863593e476b4e5440cbbd81488681',
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def unpack(p,pin,d):
    assert sha(p)==pin
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for line in z.read('SHA256SUMS').decode().splitlines():
            h,n=line.split(maxsplit=1);assert hashlib.sha256(z.read(n.strip().removeprefix('./'))).hexdigest()==h
        z.extractall(d)
def run(py,*args): subprocess.run([sys.executable,str(py),*map(str,args)],check=True)
def figure(b,g,c,out):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':10,'axes.titlesize':12})
    cols=['#3978A5','#BB6A36']
    labels=['Antarctic Peninsula','Ross Sea']
    fig,axes=plt.subplots(3,1,figsize=(8.3,8.5),gridspec_kw={'height_ratios':[1.05,.65,1.6]},layout='constrained')
    ax=axes[0]
    x=np.arange(3)
    for i,region in enumerate(['AP','Ross']):
        r=b.set_index('region').loc[region]
        v=r[['moderate300_pct','high300_pct','high1000_pct']].to_numpy(dtype=float)
        ax.plot(x,v,'o-',lw=2.2,color=cols[i],label=labels[i],ms=6)
        for j,y in enumerate(v):
            dy=4 if (i==0 or j==0) else -5
            if j==0 and i==0:dy=-5
            ax.text(j,y+dy,f'{y:.1f}',ha='center',va='center',fontsize=9,color=cols[i])
    ax.set(xticks=x,xticklabels=['SSP2-4.5\n300 km','SSP5-8.5\n300 km','SSP5-8.5\n1,000 km'],xlim=(-.18,2.18),ylim=(0,68),ylabel='Joint availability (%)')
    ax.set_title('a  Geographic search-budget contrast',loc='left',fontweight='bold')
    ax.legend(loc='upper left',frameon=False,ncol=2);ax.grid(axis='y',alpha=.15)
    ax=axes[1];v=float(g.composition_pp.iloc[0]);w=float(g.conditional_recovery_pp.iloc[0])
    ax.barh(0,w,color='#357F73',height=.42);ax.barh(0,v,left=w,color='#A6AAAE',height=.42)
    ax.text(w/2,0,f'Conditional recoverability: {w:.1f} pp',ha='center',va='center',color='white',fontweight='bold')
    ax.annotate(f'Composition: {v:.1f} pp',(w+v/2,.21),xytext=(w+v/2,.52),ha='right',va='bottom',arrowprops={'arrowstyle':'-','color':'#555'},fontsize=9)
    ax.set(xlim=(0,42),ylim=(-.44,.9),yticks=[],xlabel='AP minus Ross: percentage points')
    ax.set_title('b  Decomposition of 1,000-km availability gap',loc='left',fontweight='bold')
    ax.spines['left'].set_visible(False);ax.grid(axis='x',alpha=.15)
    ax=axes[2];order=['sst_upper','sss_lower','sst_upper__sss_lower','sic_lower__sst_upper','alternative2']
    display=['SST upper','SSS lower','SST upper + SSS lower','SIC lower + SST upper','Alternative two-bound sets']
    c=c.set_index('pattern').loc[order];y=np.arange(len(order))
    ap=c.AP_recovery1000.to_numpy()*100;ro=c.Ross_recovery1000.to_numpy()*100
    for i in range(len(y)):
        ax.plot([ro[i],ap[i]],[i,i],color='#C2C8CE',lw=2,zorder=1)
    ax.scatter(ap,y,color=cols[0],s=48,label=labels[0],zorder=3);ax.scatter(ro,y,color=cols[1],s=48,label=labels[1],zorder=3)
    for i in range(len(y)):
        ax.text(ap[i]+2,i,f'{ap[i]:.1f}',color=cols[0],va='center',fontsize=9)
        ax.text(ro[i]-2,i,f'{ro[i]:.1f}',color=cols[1],va='center',ha='right',fontsize=9)
    ax.set(yticks=y,yticklabels=display,xlim=(-1,76),ylim=(-.65,len(y)-.35),xlabel='Conditional strict recovery within 1,000 km (%)')
    ax.invert_yaxis();ax.set_title('c  Recovery within supported minimum signed classes',loc='left',fontweight='bold')
    ax.grid(axis='x',alpha=.15)
    fig.savefig(out/'Figure_S5_regional_recoverability.svg')
    fig.savefig(out/'Figure_S5_regional_recoverability.png',dpi=240);plt.close(fig)

def main():
    src,v04,*rest=map(Path,sys.argv[1:]);shards=rest[:3];pat=rest[3];out=rest[4]
    assert not out.exists()
    unpack(v04,PINS['v04'],out)
    old=out/'prior_v04';old.mkdir()
    for name in ['GCB_MAIN_TEXT_DIRECTIONAL_v04.md','GCB_MAIN_TEXT_DIRECTIONAL_v04_REVIEW.md','GCB_FIGURE_LEGENDS_DIRECTIONAL_v04.md','GCB_INTERNAL_REVIEW_GATE_v04.md','README.md','SHA256SUMS','review_qa_v04.json']:
        (out/name).rename(old/name)
    old_figs={p.name:sha(p) for p in (out/'figures').iterdir() if p.is_file()}
    eco=src.parent.parent/'ecological_connection'
    dest=out/'aggregate_replay'
    run(eco/'radius_cross_budget.py',v04,*shards,dest/'cross_budget')
    run(eco/'region_recovery_decomposition.py',*shards,dest/'regional_recovery')
    run(eco/'signed_pattern_recovery_bounds.py',*shards,dest/'signed_bounds'/'pattern_recovery_bounds.csv')
    unpack(pat,PINS['pattern'],dest/'signed_patterns')
    pc=pd.read_csv(dest/'signed_patterns'/'pattern_comparison.csv')
    b=pd.read_csv(dest/'regional_recovery'/'cross_budget_components.csv')
    g=pd.read_csv(dest/'regional_recovery'/'regional_gap_decomposition.csv')
    primary='cohort=="recorded" and period=="2081-2100" and multiplier==1 and weight=="tile_model"'
    b=b.query(primary).copy();g=g.query(primary+' and scenario=="ssp585"').copy()
    c=pc.query(primary+' and scenario=="ssp585" and support_status=="DESCRIPTIVE_SUPPORT"').copy()
    assert len(b)==2 and len(g)==1 and len(c)==5
    assert set(c.pattern)=={'sst_upper','sss_lower','sst_upper__sss_lower','sic_lower__sst_upper','alternative2'}
    assert np.allclose(b.set_index('region').loc[['AP','Ross'],'distance_gain_pp'],[39.118199,6.079636],atol=1e-6)
    assert np.allclose(g[['availability_gap_pp','composition_pp','conditional_recovery_pp']].iloc[0],[36.382051,.595410,35.786641],atol=1e-6)
    assert np.allclose(c.set_index('pattern').loc['sst_upper__sss_lower',['AP_recovery1000','Ross_recovery1000']].to_numpy(dtype=float),[.44448786740369767,.0737199359143377])
    s=pc.query('cohort=="recorded" and period=="2081-2100" and scenario=="ssp585" and pattern in @c.pattern')
    assert len(s)==45 and (s.AP_minus_Ross_recovery_pp>0).all()
    bounds=pd.read_csv(dest/'signed_bounds'/'pattern_recovery_bounds.csv')
    keys=['cohort','period','scenario','multiplier','weight','pattern']
    j=pc.merge(bounds,on=keys,validate='one_to_one',suffixes=('','_bounds'));assert len(j)==144
    checked=0
    for reg in ['AP','Ross']:
        f=j[reg+'_recovery1000'].notna()
        assert ((j.loc[f,reg+'_recovery1000']>=j.loc[f,reg+'_lower']-1e-10)&(j.loc[f,reg+'_recovery1000']<=j.loc[f,reg+'_upper']+1e-10)).all()
        checked+=int(f.sum())
    assert checked==282
    for n,t in [('budget',b),('decomposition',g),('signed_classes',c)]:t.to_csv(out/'figure_source'/f'FigS5_{n}_source.csv',index=False)
    figure(b,g,c,out/'figures')
    for n,h in old_figs.items():assert sha(out/'figures'/n)==h
    assert len(list((out/'figures').glob('*.svg')))==9 and len(list((out/'figures').glob('*.png')))==9
    for n in ['GCB_MAIN_TEXT_DIRECTIONAL_v05.md','GCB_FIGURE_LEGENDS_DIRECTIONAL_v05.md','GCB_INTERNAL_REVIEW_GATE_v05.md','GCB_ADVISOR_BRIEF_v05_JA.md','build_directional_review_v05.py']:
        shutil.copy2(src/n,out/n)
    for n in ['CROSS_BUDGET_RESULT_20261204.md','REGIONAL_RECOVERY_DECOMPOSITION_20261204.md','SIGNED_PATTERN_RECOVERY_GATE_20261204.md','SIGNED_PATTERN_RECOVERY_BOUNDS_RESULT_20261204.md','SIGNED_PATTERN_RECOVERY_RESULT_20261204.md','radius_cross_budget.py','region_recovery_decomposition.py','signed_pattern_recovery_bounds.py','signed_pattern_recovery.py']:
        shutil.copy2(eco/n,out/'evidence'/n)
    text=(out/'GCB_MAIN_TEXT_DIRECTIONAL_v05.md').read_text()
    body=text.split('## Reference integration',1)[0].rstrip()
    refs=(old/'GCB_MAIN_TEXT_DIRECTIONAL_v04_REVIEW.md').read_text().split('## References',1)
    assert len(refs)==2
    (out/'GCB_MAIN_TEXT_DIRECTIONAL_v05_REVIEW.md').write_text(body+'\n\n## References'+refs[1])
    legends=(out/'GCB_FIGURE_LEGENDS_DIRECTIONAL_v05.md').read_text()
    assert re.findall(r'\*\*Figure (\S+)\.',legends)==['1','2','3','4','S1','S2','S3','S4','S5']
    receipt={'status':'INTERNAL_AUTHOR_REVIEW_HOLD','v04_artifact':15816342708,'signed_artifact':15828288130,'old_figure_bytes_unchanged':True,'figure_pairs':9,'signed_class_bounds_checked':checked,'supported_signed_classes':5,'positive_sensitivity_summaries':len(s),'limits':'No biological outcome validation, native-field re-extraction, source-rights clearance or submission.'}
    (out/'review_qa_v05.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (out/'README.md').write_text('# Directional GCB v0.5 — internal author review only\n\nRead GCB_MAIN_TEXT_DIRECTIONAL_v05_REVIEW.md, the v0.5 legends and figures/. Main figures 1–4 are unchanged; S5 consolidates the new regional diagnostics. All numerical evidence, sensitivity tables, code and prior review documents are retained. See the Japanese advisor brief and review gate. Do not circulate externally or infer biological validation; source permissions and durable reviewer access remain unresolved.\n')
    files=sorted(x for x in out.rglob('*') if x.is_file() and x!=out/'SHA256SUMS')
    (out/'SHA256SUMS').write_text(''.join(f'{sha(x)}  {x.relative_to(out).as_posix()}\n' for x in files))
    print('GCB_V05_REVIEW',json.dumps(receipt),flush=True)
if __name__=='__main__':main()
