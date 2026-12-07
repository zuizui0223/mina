"""Extract prior low-ice distances on the archived Bremen daily ASI grid."""
import argparse
import sys
from pathlib import Path
import pandas as pd

SITES = {'Crozier': (169.2165764, -77.4499390), 'Signy A43': (-45.5855, -60.72755),
         'Signy Gourlay': (-45.5875, -60.73055), 'Petrels': (140+1/60, -(66+40/60))}
WINDOWS = {
    'Crozier': [(2016, '12-19', '01-16'), (2017, '12-19', '01-16'),
                (2018, '12-19', '01-16'), (2022, '12-10', '01-23')],
    'Signy A43': [(2007, '12-22', '01-04')],
    'Signy Gourlay': [(2011, '12-20', '01-20'), (2013,'12-18','01-25'), (2015,'12-19','01-25')]
}

def main(parent, cache, output):
    sys.path.insert(0, str(parent.resolve()))
    from fetch_ice import download
    import compare
    compare.SITES.update(SITES)
    dates = {}
    for site, windows in WINDOWS.items():
        dates[site] = sorted({d for y, start, end in windows for d in pd.date_range(f'{y}-{start}',f'{y+1}-{end}')})
    dates['Petrels'] = sorted(pd.to_datetime(pd.read_csv(output/'petrels/trips.csv').date.unique()))
    days = {d - pd.Timedelta(days=i) for week in dates.values() for d in week for i in range(3)}
    manifest = download(days, cache)
    manifest.to_csv(output/'coarse_sources.csv', index=False)
    rows = []
    for site, departures in dates.items():
        data = {}
        # Each austral season uses the georeferencing supplied in that season's files.
        # The source changes its CRS between the 2022/23 and 2023/24 series.
        for season in sorted({d.year-int(d.month<7) for d in departures}):
            subset = [d for d in departures if d.year-int(d.month<7)==season]
            data.update(compare.sample_ice(site, subset, cache))
        for d in departures:
            prior = data.get(d - pd.Timedelta(days=1), {})
            current = data.get(d, {})
            rows.append(dict(site=site, date=d.date(), prior_km=prior.get('km'),
                        single_prior_km=prior.get('one_km'), prior_sic=prior.get('sic'),
                        sic=current.get('sic') if current.get('cover',0)>=.8 else None,
                        ring_cells=current.get('ring_cells'), coverage=current.get('cover')))
    pd.DataFrame(rows).to_csv(output/'coarse_days.csv',index=False,float_format='%.7f')

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('parent',type=Path,help='directory containing the previous compare.py and fetch_ice.py')
    p.add_argument('cache',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    main(a.parent,a.cache,a.output)
