"""Rebuild the five prior Palmer/Signy rosters and replay Ross diagnostic.

Fetches hash-pinned original census files if absent. Original panel definition
and QA receipts at zuizui0223/mina, commit 94fadb8ddd62e2ea6ac53b4d9605fdab61b21ff1.
"""
import csv
from collections import defaultdict
import hashlib
import io
import json
from pathlib import Path
import sys
import urllib.request
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ross_basin import compare, log_effective, SEED, DRAWS

BASE = 'https://ramadda.data.bas.ac.uk/repository/entry/show?entryid='
SOURCES = {
    'palmer.source.csv': (
        'https://pallter-data.marine.rutgers.edu/erddap/tabledap/AdeliePenguinCensus.csv?study_name,time,island_name,colony_code,num_breeding_pairs',
        'b4ef04e2275ea779fc8fe54fa13528dc2052d37dd88a60c811d54c7601f67b16'),
    'signy_ad.zip': (BASE + 'daf2c4fd-c1e3-4e65-851f-d11f02c5b69d&output=zip.tree',
                     '585f87928ed64d8982ef5bd86d8a785c38df65c39223d88ec17425854c786d62'),
    'signy_ch.zip': (BASE + 'd0633a9b-8c56-4ae5-88bf-6ec6ba9017b9&output=zip.tree',
                     'e50e98719ba5eedc6f5e617e0c7aa404ebfba15bc22a51e93e78cd4443bf787b'),
}
SIGNY_UNITS = {'ad': ('A1+A60', 'A2', 'A3', 'A4', 'A64'),
               'ch': ('C15', 'C16', 'C17', 'C18', 'C46', 'C47', 'C79', 'C80', 'C81')}
SIGNY_YEARS = sorted(set(range(1996, 2020)) - {1997, 2010})


def original_rows(name):
    url, sha = SOURCES[name]
    f = HERE / name
    if not f.exists():
        with urllib.request.urlopen(url, timeout=120) as r:
            f.write_bytes(r.read())
    b = f.read_bytes()
    if name.endswith('.zip'):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            member, = [n for n in z.namelist() if n.endswith('_breeding_success.csv')]
            b = z.read(member)
    assert hashlib.sha256(b).hexdigest() == sha
    return csv.DictReader(io.StringIO(b.decode('latin-1')))


def palmer_populations():
    rows = defaultdict(lambda: defaultdict(dict))
    for r in original_rows('palmer.source.csv'):
        pop = r['island_name']
        if pop not in ('COR', 'HUM', 'LIT') or r['num_breeding_pairs'] in ('', 'NA', 'NaN'):
            continue
        yr, code = int(r['time'][:4]), r['colony_code']
        assert code not in rows[pop][yr]
        rows[pop][yr][code] = int(r['num_breeding_pairs'])
    for pop in ('COR', 'HUM', 'LIT'):
        years = sorted(rows[pop])
        units = sorted(rows[pop][years[0]])
        assert all(set(row) == set(units) for row in rows[pop].values())
        yield 'Palmer_' + pop, years, units, np.array([
            [rows[pop][year][unit] for unit in units] for year in years])


def signy_population(sp):
    rows = defaultdict(int)
    for r in original_rows('signy_' + sp + '.zip'):
        year = int(r['SEASON'][:4])
        unit = r['COLONY'].strip().replace(' ', '')
        if sp == 'ad' and unit in ('A1', 'A60'):
            unit = 'A1+A60'
        if year not in SIGNY_YEARS or unit not in SIGNY_UNITS[sp]:
            continue
        count = int(r['TOTAL_NUMBER_OF_PAIRS'])
        assert count >= 0
        rows[(year, unit)] += count
    assert set(rows) == {(y, u) for y in SIGNY_YEARS for u in SIGNY_UNITS[sp]}
    return 'Signy_' + sp, SIGNY_YEARS, SIGNY_UNITS[sp], np.array([
        [rows[(year, unit)] for unit in SIGNY_UNITS[sp]] for year in SIGNY_YEARS])


def main():
    orig = json.loads((HERE / 'original_endpoints.json').read_text())
    rng = np.random.default_rng(SEED)
    out = {'sources': SOURCES, 'seed': SEED, 'draws': DRAWS, 'panels': {}}
    tidy = []
    for name, years_raw, units, counts in [*palmer_populations(),
                                          signy_population('ad'), signy_population('ch')]:
        all_years = np.array(years_raw)
        positive = counts.sum(axis=1) > 0
        years, mat = all_years[positive], counts[positive]
        assert np.all(counts >= 0)
        effective = np.exp(log_effective(mat))
        if name.startswith('Palmer'):
            ref = orig['palmer'][name.split('_')[1]]
            np.testing.assert_allclose(effective[[0,-1]], [ref['first_neff'], ref['last_neff']],
                                       rtol=0, atol=1e-10)
        else:
            ref = orig[name.lower()]
            assert sorted(map(int, ref)) == years.tolist()
            np.testing.assert_allclose(effective, [ref[str(y)] for y in years], rtol=0, atol=1e-10)
        summary = compare(mat, years, rng)
        summary.update({'units': list(units), 'years': years.tolist(), 'structurally_zero_years':
                        all_years[~positive].tolist(), 'N_first': int(mat[0].sum()),
                        'N_last': int(mat[-1].sum()), 'E_first': effective[0], 'E_last': effective[-1]})
        if name == 'Palmer_LIT':
            # Endpoint remains full positive-total panel. Check dependence on last
            # near-extirpation years by showing its minimum observed total.
            summary['min_positive_total'] = int(mat.sum(axis=1).min())
        out['panels'][name] = summary
        for year, arr in zip(all_years, counts):
            for u, n in zip(units, arr):
                tidy.append((name, int(year), u, int(n)))
    with (HERE / 'unit_counts.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['panel','season_start','unit','breeding_pairs']); w.writerows(tidy)
    (HERE / 'panels_result.json').write_text(json.dumps(out, indent=2) + '\n')


if __name__ == '__main__':
    main()
