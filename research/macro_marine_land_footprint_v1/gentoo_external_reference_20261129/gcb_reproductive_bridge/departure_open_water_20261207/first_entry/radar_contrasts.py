"""Secondary physical proxy: evaluate day pairs for each pre-specified dual-HH/HV threshold.

This is a contrast in distance to dark backscatter patches. The code does not
assign open-water truth to a patch. No dark patch is treated as missing.
"""
import itertools
from pathlib import Path
import numpy as np
import pandas as pd

P=Path(__file__).resolve().parent
def disjoint(edges):
    best=[]
    def score(selected):
        return (-len(selected),sum(x['delta_sic'] for x in selected),
                sum(x['days_apart'] for x in selected),tuple(x['near_date']+x['far_date'] for x in selected))
    def visit(index,used,selected):
        nonlocal best
        if index==len(edges):
            if score(selected)<score(best):best=selected.copy()
            return
        e=edges[index]
        identifiers={e[k] for k in ('near_date','far_date','near_scene','far_scene')}
        if not identifiers & used:
            visit(index+1,used|identifiers,selected+[e])
        visit(index+1,used,selected)
    visit(0,set(),[])
    return best

def calculate(pressure,radar,sea):
    links,daypairs=[],[]
    for offset,rows in pressure.query("status_2=='detected' and chick_supported==True").groupby('gate_clock_utc_offset_h'):
        for rule in ['loose','main','strict']:
            subset=[]
            for r in rows.itertuples():
                gate=pd.to_datetime(r.gate_utc,utc=True)
                recent=radar[pd.to_datetime(radar.start_utc,utc=True).ge(gate-pd.Timedelta(hours=24))&
                             pd.to_datetime(radar.end_utc,utc=True).lt(gate)].sort_values('end_utc')
                if recent.empty:continue
                image=recent.iloc[-1]
                date=gate.strftime('%Y-%m-%d')
                row=dict(offset=offset,rule=rule,date=date,gate_utc=gate,bird=r.bird,scene=image.scene,
                         km=image[rule+'_nearest_dark_m']/1000,sic=sea.get(date,np.nan),minutes=r.mins_2)
                links.append(row)
                if np.isfinite(row['km']):subset.append(row)
            if not subset:continue
            df=pd.DataFrame(subset)
            agg=[]
            for date,g in df.groupby('date'):
                best=sorted(g.groupby('scene'),key=lambda pair:(pair[1].bird.nunique(),pair[0]),reverse=True)[0][1]
                agg.append(dict(date=date,km=best.km.iloc[0],scene=best.scene.iloc[0],sic=best.sic.iloc[0],
                                minutes=best.groupby('bird').minutes.mean().mean(),trips=len(best)))
            edges=[]
            for a,b in itertools.combinations(agg,2):
                near,far=(a,b) if a['km']<b['km'] else (b,a)
                gap=abs((pd.Timestamp(a['date'])-pd.Timestamp(b['date'])).days)
                sic=abs(a['sic']-b['sic'])
                if gap<=7 and sic<=5 and far['km']-near['km']>=1 and a['scene']!=b['scene']:
                    edges.append(dict(offset=offset,rule=rule,near_date=near['date'],far_date=far['date'],
                        near_scene=near['scene'],far_scene=far['scene'],near_km=near['km'],far_km=far['km'],
                        delta_sic=sic,days_apart=gap,near_minutes=near['minutes'],far_minutes=far['minutes'],
                        far_minus_near_min=far['minutes']-near['minutes']))
            selected=disjoint(edges)
            for e in edges:daypairs.append(dict(**e,selected=e in selected))
    return pd.DataFrame(links),pd.DataFrame(daypairs)
if __name__=='__main__':
    sea=pd.read_csv(P/'crozier_background.csv').set_index('date').sic
    linksets,pairsets=[],[]
    for season,sfx in [(2017,'_1718'),(2018,'')]:
        l,p=calculate(pd.read_csv(P/f'external/crozier_pressure{sfx}.csv'),pd.read_csv(P/f'crozier_radar/radar_scenes{sfx}.csv'),sea)
        linksets.append(l.assign(season=season))
        pairsets.append(p.assign(season=season))
    links,pairs=pd.concat(linksets),pd.concat(pairsets)
    links.to_csv(P/'dark_patch_links.csv',index=False,float_format='%.5f')
    cols=['season','offset','rule','near_date','far_date','near_scene','far_scene','near_km','far_km','delta_sic','days_apart',
          'near_minutes','far_minutes','far_minus_near_min','selected']
    pairs.reindex(columns=cols).to_csv(P/'dark_patch_pairs.csv',index=False,float_format='%.5f')
    accepted=pairs[pairs.selected & pairs.offset.eq(13)]
    print(accepted.groupby(['season','rule']).far_minus_near_min.agg(['count','mean']).to_string())
