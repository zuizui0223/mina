"""Select disjoint calendar contrasts using exposures alone; estimate rates per equally weighted bird-day."""
from itertools import combinations, product
from pathlib import Path
import numpy as np
import pandas as pd
import networkx as nx

ROOT = Path(__file__).resolve().parent

def choose(group, local='prior_km', regional='sic', minimum=6.25):
    g = group.dropna(subset=[local,regional]).set_index('date').sort_index()
    graph = nx.Graph()
    for a,b in combinations(g.index,2):
        days = (pd.Timestamp(b)-pd.Timestamp(a)).days
        delta = abs(g.loc[a,regional]-g.loc[b,regional])
        if days<=7 and delta<=5 and abs(g.loc[a,local]-g.loc[b,local])>=minimum:
            graph.add_edge(a,b,weight=-int(round(delta*1000))*1000-days)
    matches = nx.max_weight_matching(graph,maxcardinality=True,weight='weight')
    for a,b in sorted((min(e),max(e)) for e in matches):
        near, far = (a,b) if g.loc[a,local]<g.loc[b,local] else (b,a)
        yield near,far,g.loc[near],g.loc[far]

def records():
    croz = pd.read_csv(ROOT/'crozier/feeding_bouts.csv').query("time_axis=='original' and status=='observed'").copy()
    raw = pd.read_csv(ROOT/'crozier/pressure_budget.csv')
    c = croz.merge(raw,on=['bird','season','gate_utc'],validate='one_to_one',suffixes=('','_raw'))
    c['date'] = c.gate_utc.str[:10]
    c['stage'] = 'chicks confirmed'
    c['first_to_bout_min'] = c.first_bout_from_2dbar_47_6_s/60
    c['to_first_F_min'] = c.first_F_from_2dbar_s/60
    c['gate_to_bout_min'] = c.first_bout_from_gate_47_6_s/60
    c['first_to_bout30_min'] = c.first_bout_from_2dbar_30_s/60
    c['first_to_bout90_min'] = c.first_bout_from_2dbar_90_s/60
    c['F_dive_h'] = c.published_f_seconds/3600
    c['F_h_per_24span'] = 24*c.published_f_seconds/c.span_2_s
    c['all_dive_h_per_24span'] = 24*c.submerged_2_s/c.span_2_s
    c['span_h'] = c.span_2_s/3600
    yield 'Crozier', c, ['first_to_bout_min','to_first_F_min','gate_to_bout_min','F_dive_h','F_h_per_24span','all_dive_h_per_24span','span_h','first_to_bout30_min','first_to_bout90_min']
    p = pd.read_csv(ROOT/'petrels/trips.csv')
    p['stage'] = 'chicks confirmed'
    yield 'Petrels', p[p.chicks_known], ['feed_h_per_day','feed_h','dive_h_per_day','hours']
    s = pd.read_csv(ROOT/'signy/signy_trips.csv')
    for site,g in s.groupby('site'):
        yield 'Signy '+site,g,['bout_from_first_deep_10_min','dive_minutes_first6h','dive_minutes_whole','nest_to_bout_km']
    sp = pd.read_csv(ROOT/'spatial/trips.csv')
    # Both GPS bounds must give the same UTC date for a prior-day chart.
    sp = sp[sp.last_core.str[:10].eq(sp.first_offshore.str[:10]) & sp.inside_prior_guard_window].copy()
    sp['date'] = sp.last_core.str[:10]
    sp['season'] = 2022
    sp['stage'] = 'provisioning window'
    sp['bird'] = sp.deployment
    sp['F_h_per_24span'] = .4*sp.foraging_dive_minutes/sp.first_last_dive_span_hr
    yield 'Crozier GPS',sp,['first_F_from_first_dive_min','first_F_range_km','foraging_dive_minutes','F_h_per_24span']

def main():
    env = pd.read_csv(ROOT/'coarse_days.csv')
    outputs,counts=[],[]
    for site,events,metrics in records():
        ice = env[env.site.eq('Crozier' if site=='Crozier GPS' else site)]
        for (season,stage),g in events.groupby(['season','stage']):
            bird_days = g.groupby(['date','bird'])[metrics].mean().reset_index()
            days = bird_days.groupby('date')[metrics].mean()
            days['birds'] = bird_days.groupby('date').size()
            days = days.reset_index().merge(ice,on='date',how='left',validate='one_to_one')
            for method,local,region in [('primary','prior_km','sic'),('single prior','single_prior_km','sic'),
                                         ('prior regional','prior_km','prior_sic')]:
                included = list(choose(days,local,region))
                counts.append(dict(site=site,season=season,stage=stage,method=method,trips=len(g),
                    deployments=g.bird.nunique(),dates=g.date.nunique(),
                    physical_dates=days[[local,region]].dropna().shape[0],pairs=len(included)))
                for near,far,n,f in included:
                    for metric in metrics:
                        bn = bird_days[bird_days.date.eq(near)&bird_days[metric].notna()]
                        bf = bird_days[bird_days.date.eq(far)&bird_days[metric].notna()]
                        outputs.append(dict(site=site,season=season,stage=stage,method=method,near_date=near,far_date=far,
                            near_km=n[local],far_km=f[local],near_sic=n[region],far_sic=f[region],
                            metric=metric,near=n[metric],far=f[metric],far_minus_near=f[metric]-n[metric],
                            near_birds=len(bn),far_birds=len(bf),shared_birds=len(set(bn.bird)&set(bf.bird))))
    support=pd.DataFrame(counts)
    support.to_csv(ROOT/'coarse_support.csv',index=False)
    pairs=pd.DataFrame(outputs)
    pairs.to_csv(ROOT/'coarse_pairs.csv',index=False,float_format='%.6f')
    res=[]
    for (site,method,metric),g in pairs.dropna(subset=['far_minus_near']).groupby(['site','method','metric']):
        x=g.groupby('season').far_minus_near.mean()
        # Season sign flips quantify the discrete resolution of the independent replicates.
        flips=([abs(np.mean(x.to_numpy()*s)) for s in product([-1,1],repeat=len(x))] if len(x)>1 else [])
        leave=[x.drop(i).mean() for i in x.index] if len(x)>1 else []
        res.append(dict(site=site,method=method,metric=metric,pairs=len(g),seasons=len(x),
            mean_near=g.groupby('season').near.mean().mean(),mean_far=g.groupby('season').far.mean().mean(),
            difference=x.mean(),positive_pairs=(g.far_minus_near>0).sum(),positive_seasons=(x>0).sum(),
            loo_low=min(leave,default=np.nan),loo_high=max(leave,default=np.nan),
            signflip_p=np.mean(np.array(flips)>=abs(x.mean())-1e-12) if flips else np.nan))
    pd.DataFrame(res).to_csv(ROOT/'coarse_effects.csv',index=False,float_format='%.6f')

if __name__ == '__main__':
    main()
