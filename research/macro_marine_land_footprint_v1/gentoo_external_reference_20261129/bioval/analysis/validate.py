"""Rank subsequently measured Gentoo nest trends within pre-defined spatial blocks."""
import argparse
import itertools
import json
import math
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
EPS = 1e-12


def eligible(frame):
    years = frame['season']
    return len(frame) >= 3 and years.max() - years.min() >= 4


def site_trends(annual):
    post = annual.loc[annual.season.between(2015, 2025)].copy()
    assert not post.duplicated(['site_id','season']).any()
    assert post['vantage'].eq('ground').all() and post['valid_nest_count'].ge(0).all()
    trends = []
    for site, available in post.groupby('site_id'):
        if not eligible(available):
            continue
        groups = [('all_sources', available)]
        by_source = [g for _, g in available.groupby('citekey') if eligible(g)]
        if by_source:
            common = sorted(by_source, key=lambda g: (-len(g), -g.season.max()+g.season.min(), g.citekey.iloc[0]))[0]
            groups.append(('single_source', common))
        for design, sample in groups:
            sample = sample.sort_values('season')
            x = sample.season.to_numpy()
            y = np.log1p(sample.valid_nest_count.to_numpy(dtype=float))
            i,j = np.triu_indices(len(x),1)
            median_slope = np.median((y[j]-y[i])/(x[j]-x[i]))
            trends.append(dict(design=design, site_id=site,site_name=sample.site_name.iloc[0],
                               tile=sample.tile.iloc[0],block=sample.block.iloc[0],region=sample.region.iloc[0],
                               seasons='|'.join(map(str,x)),nest_counts='|'.join(str(int(v)) for v in sample.valid_nest_count),
                               n_seasons=len(x),span=x[-1]-x[0],source_keys='|'.join(sorted(set(sample.citekey))),
                               theil_sen=median_slope,ols=np.polyfit(x-x[0],y,1)[0]))
    return pd.DataFrame(trends)


def tile_responses(trends,paired):
    rows=[]
    for design, sample in trends.groupby('design'):
        for (tile,block), group in sample.groupby(['tile','block']):
            for estimator in ['theil_sen','ols']:
                rows.append(dict(cohort=f'{design}_{estimator}',tile=tile,block=block,
                                 n_sites=len(group),n_site_seasons=group.n_seasons.sum(),
                                 roster='|'.join(sorted(group.site_id)),response=group[estimator].mean()))
    for p in paired.itertuples():
        if p.comparison!='2015-2019__2020-2025':
            continue
        rows.append(dict(cohort=f'paired_post_min{p.minimum_per_window}_source{p.matched_citation}',
                         tile=p.tile,block=p.block,n_sites=p.n_sites,n_site_seasons=np.nan,roster=p.roster,response=p.change_log1p))
    return pd.DataFrame(rows)


def signs(differences):
    return np.where(np.abs(differences)<=EPS,0,np.sign(differences)).astype(int)


def pair_statistics(group, prediction, permute):
    x = group[prediction].to_numpy(); y=group.response.to_numpy()
    i,j = np.triu_indices(len(x),1)
    xp=signs(x[j]-x[i]);yp=signs(y[j]-y[i]);products=xp*yp
    counts={label:int((products==v).sum()) for label,v in [('agree',1),('disagree',-1),('ties',0)]}
    numerator=int(len(i)+products.sum());denominator=2*len(i)
    null=None
    if permute:
        assert len(group)<=8, 'exact conditional permutation size no longer feasible'
        null=Counter()
        for perm in itertools.permutations(y):
            a=np.array(perm)
            null[int(len(i)+xp @ signs(a[j]-a[i]))]+=1
    return dict(tiles=len(group),pairs=len(i),**counts,concordance=numerator/denominator),Fraction(numerator,denominator),null


def exact_tail(info, observed):
    # Integer counts in each component PMF are convolved on an exact common grid.
    denoms=[2*g['pairs'] for g,_,_ in info]
    unit=math.lcm(*denoms);combined=Counter({0:1})
    for (_,_,pmf),denom in zip(info,denoms):
        result=Counter()
        for a,n in combined.items():
            for b,m in pmf.items():
                result[a+(unit//denom)*b] += n*m
        combined=result
    scale=unit*len(info)
    distance=abs(observed-Fraction(1,2))
    return sum(freq for value,freq in combined.items() if abs(Fraction(value,scale)-Fraction(1,2))>=distance)/sum(combined.values())


def evaluate(tiles,features):
    summaries=[];by_block=[]; omission=[];joined=[]
    for cohort,resp in tiles.groupby('cohort'):
        if resp.duplicated('tile').any():raise ValueError('duplicate response tile')
        for ref,columns,feature in features:
            data=resp.merge(feature,on=['tile','block'],how='left',validate='one_to_one')
            common=data.dropna(subset=list(columns)); joined.append(common.assign(reference=ref))
            for col,label in columns.items():
                stats=[]; can_test=cohort=='all_sources_theil_sen'
                for block,group in common.groupby('block'):
                    if len(group)<2:continue
                    b,frac,perm=pair_statistics(group,col,can_test)
                    b['block']=block;stats.append((b,frac,perm))
                    by_block.append(dict(cohort=cohort,reference=ref,predictor=label,**b))
                if not stats:continue
                c=sum(x[1] for x in stats)/len(stats);pairs=sum(x[0]['pairs'] for x in stats)
                p=exact_tail(stats,c) if can_test else np.nan
                n_rows=sum(x[0]['tiles'] for x in stats)
                v=common[common.block.isin([s[0]['block'] for s in stats])]
                summaries.append(dict(cohort=cohort,reference=ref,predictor=label,eligible_sites=resp.n_sites.sum(),
                                 eligible_tiles=len(resp),scored_tiles=len(common),all_scored_blocks=common.block.nunique(),
                                 informative_blocks=len(stats),compared_tiles=n_rows,compared_sites=v.n_sites.sum(),
                                 pairs=pairs,agree=sum(s[0]['agree'] for s in stats),disagree=sum(s[0]['disagree'] for s in stats),
                                 ties=sum(s[0]['ties'] for s in stats),balanced_concordance=float(c),
                                 pooled_concordance=sum(float(s[1])*s[0]['pairs'] for s in stats)/pairs,
                                 unstratified_spearman=spearmanr(common[col],common.response).statistic if common[col].nunique()>1 else np.nan,
                                 exact_permutation_two_sided=p))
                if len(stats)>1:
                    for b,frac,_ in stats:
                        omission.append(dict(cohort=cohort,reference=ref,predictor=label,omitted=b['block'],
                                             concordance=float((len(stats)*c-frac)/(len(stats)-1))))
    return tuple(map(pd.DataFrame,[summaries,by_block,omission])),pd.concat(joined,ignore_index=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--p100',type=Path,help='P100 CSV with tile, block and value column specified by --p100-column')
    parser.add_argument('--p100-column',default='p100')
    args=parser.parse_args(); root=args.root;out=root/'analysis';out.mkdir(exist_ok=True)
    trends=site_trends(pd.read_csv(root/'counts/unique_ground_site_seasons.csv'))
    tiles=tile_responses(trends,pd.read_csv(root/'counts/paired_tiles.csv'))
    trends.to_csv(out/'site_trends.csv',index=False);tiles.to_csv(out/'tile_trends.csv',index=False)
    scores=pd.read_csv(root/'climate/tile_scores.csv')
    features=[]
    for ref in ['pre2015_expanded','pre2015_antarctic','pre2015_ssi']:
        features.append((ref,{'score_joint':'SIC_SSS_SST','score_sic':'SIC'},
                         scores.loc[scores.reference.eq(ref),['tile','block','score_joint','score_sic']]))
    if args.p100:
        poly=pd.read_csv(args.p100).rename(columns={args.p100_column:'p100'})
        features.append(('historical_polynya',{'p100':'P100'},poly[['tile','block','p100']]))
    (summary,blocks,omissions),joined=evaluate(tiles,features)
    joined.to_csv(out/'analysis_join.csv',index=False)
    summary.to_csv(out/'summary.csv',index=False);blocks.to_csv(out/'blocks.csv',index=False);omissions.to_csv(out/'remove_block.csv',index=False)
    print(summary.loc[summary.cohort.eq('all_sources_theil_sen'), ['reference','predictor','eligible_sites','eligible_tiles','compared_tiles','informative_blocks','pairs','agree','disagree','ties','balanced_concordance','pooled_concordance','exact_permutation_two_sided']].to_string(index=False))


if __name__=='__main__':
    main()
