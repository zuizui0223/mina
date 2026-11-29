"""Independent reproductive-count and concordance audit of ../PROTOCOL.md."""
from pathlib import Path
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations
import json
import math

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr, theilslopes

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'audit'


def pair_counts(predictor, trend):
    totals = Counter(dict(win=0, lose=0, tied=0, tied_predictor=0, tied_outcome=0, both_tied=0))
    for (x,y),(xp,yp) in combinations(zip(predictor,trend),2):
        if x==xp or y==yp:
            totals['tied'] += 1
            totals['tied_predictor'] += int(x==xp)
            totals['tied_outcome'] += int(y==yp)
            totals['both_tied'] += int(x==xp and y==yp)
        elif (x>xp)==(y>yp):
            totals['win'] += 1
        else:
            totals['lose'] += 1
    n = totals['win'] + totals['lose'] + totals['tied']
    return totals, n, Fraction(2*totals['win'] + totals['tied'], 2*n)


def summarize(data, score, reference):
    blockrows, bs, hist = [], {}, {}
    for block,part in data.groupby('block'):
        x=part[score].to_numpy();y=part['mean_slope'].to_numpy()
        counts,n,c=pair_counts(x,y);bs[block]=c
        blockrows.append(dict(reference=reference,score=score,block=block,tiles=len(part),
                              sites=int(part.sites.sum()),pairs=n,C=float(c),**dict(counts)))
        if math.factorial(len(part)) <= 50000:
            hist[block]=Counter(pair_counts(x,yp)[2] for yp in permutations(y))
    equal=sum(bs.values())/len(bs)
    all_pairs=sum(r['pairs'] for r in blockrows)
    pnum,pden=None,None
    if len(hist)==len(bs):
        null = {Fraction(0):1}
        for h in hist.values():
            nxt=Counter()
            for c,k in null.items():
                for d,m in h.items(): nxt[c+d] += k*m
            null=nxt
        center=Fraction(len(bs),2); observed=abs(sum(bs.values())-center)
        pnum=sum(k for c,k in null.items() if abs(c-center)>=observed);pden=sum(null.values())
    out={'blocks':len(bs),'tiles':len(data),'sites':int(data.sites.sum()),'pairs':all_pairs,
         'block_balanced':float(equal),
         'pair_pooled':sum((r['win']+r['tied']/2) for r in blockrows)/all_pairs,
         'win':sum(r['win'] for r in blockrows),'lose':sum(r['lose'] for r in blockrows),
         'tied':sum(r['tied'] for r in blockrows),'tied_predictor':sum(r['tied_predictor'] for r in blockrows),
         'tied_outcome':sum(r['tied_outcome'] for r in blockrows),
         'omitted_block_scores':{k:float((sum(bs.values())-v)/(len(bs)-1)) for k,v in bs.items()},
         'exact_p_numerator':pnum,'exact_p_denominator':pden,
         'exact_p_two_sided':None if pden is None else pnum/pden,
         'pearson_r_all_informative_tiles':float(pearsonr(data[score],data.mean_slope).statistic),
         'spearman_rho_all_informative_tiles':float(spearmanr(data[score],data.mean_slope).statistic)}
    return blockrows,out


def main():
    # Rebuild eligibility from raw-column file containing all methods and duplicates.
    c=pd.read_csv(ROOT/'counts/gepe_frame_nest_records.csv')
    c=c[c.season.between(2015,2025) & c.vantage.eq('ground')].copy()
    c=c[~c.duplicated(['site_id','season'],keep=False)]
    c=c[c.citekey.notna() & (((c['count']>0)&(c.presence==1))|((c['count']==0)&(c.presence==0)))]
    sites=[]
    for sid,a in c.groupby('site_id'):
        y=a.season.to_numpy();v=a['count'].to_numpy()
        if len(a)<3 or max(y)-min(y)<4: continue
        assert len(a.tile.unique())==1 and len(a.block.unique())==1
        ts=float(theilslopes(np.log1p(v),y).slope)
        sites.append(dict(site_id=sid,tile=int(a.tile.iloc[0]),block=a.block.iloc[0],seasons=len(a),
                          start=int(min(y)),end=int(max(y)),slope=ts))
    site=pd.DataFrame(sites);site.to_csv(OUT/'site_slopes.csv',index=False)
    t=site.groupby(['tile','block'],as_index=False).agg(mean_slope=('slope','mean'),sites=('site_id','size'))
    t.to_csv(OUT/'tile_trends.csv',index=False)
    s=pd.read_csv(ROOT/'climate/tile_scores.csv')
    result={'all_eligible':{'sites':len(site),'tiles':len(t),'blocks':t.block.nunique(),
                            'site_seasons':int(site.seasons.sum())},'references':{}}
    rows=[]
    for ref,ss in s[s.reference.isin(['pre2015_expanded','pre2015_antarctic'])].groupby('reference'):
        j=t.merge(ss[['tile','block','score_sic','score_joint']],on=['tile','block'],validate='one_to_one')
        m=j[j.groupby('block').tile.transform('size')>=2].copy()
        result['references'][ref]={}
        for sc in ['score_sic','score_joint']:
            bl,res=summarize(m,sc,ref)
            res['pearson_r_all_matched_tiles_including_singletons']=float(pearsonr(j[sc],j.mean_slope).statistic)
            rows+=bl;result['references'][ref][sc]=res
        result['references'][ref]['delta_joint_minus_sic']=(
            result['references'][ref]['score_joint']['block_balanced']-
            result['references'][ref]['score_sic']['block_balanced'])
    assert 'pre2015_expanded' in result['references']
    pd.DataFrame(rows).to_csv(OUT/'block_comparison.csv',index=False)
    (OUT/'decision.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    main()
