"""Post hoc Ross Island basin-model diagnostic on the two established phases.

Inputs are source-derived breeding-pair counts and the original Ross V2 receipt
from zuizui0223/mina at 58fd7f4d0246c19344098dc5ce309343514346d2. Source DOI:
10.7931/kf06-x745. Run python ross_basin.py from any directory (NumPy, SciPy).
"""
from pathlib import Path
import csv
import hashlib
import json

import numpy as np
from scipy.stats import random_table


ROOT = Path(__file__).resolve().parent
DRAWS = 19999
SEED = 20261129
SOURCE_BLOB = 'eaf47bf87158ef219d75b1be9eb8e50d0703ebaa'
EXPECTED = ['year', 'Cape Royds', 'Cape Bird South', 'Cape Bird Middle',
            'Cape Bird North', 'Cape Crozier West', 'Cape Crozier East']


def log_effective(counts):
    share = counts / counts.sum(axis=-1, keepdims=True)
    return -np.log((share ** 2).sum(axis=-1))


def slopes(x, y):
    x = x - x.mean()
    return np.sum(x * y, axis=-1) / (x @ x)


def null_summary(x, observed):
    lo, med, hi = np.quantile(x, [.025, .5, .975])
    return {'q025': float(lo), 'median': float(med), 'q975': float(hi),
            'mc_lower_tail': (1 + int(np.sum(x <= observed))) / (len(x) + 1),
            'mc_upper_tail': (1 + int(np.sum(x >= observed))) / (len(x) + 1)}


def compare(mat, years, rng):
    totals = mat.sum(axis=1)
    pooled = mat.sum(axis=0)
    log_n = np.log(totals)
    log_e = log_effective(mat)
    obs = float(slopes(log_n, log_e))
    actual_year_pairs = np.diff(years) == 1
    adjacent = float(slopes(np.diff(log_n)[actual_year_pairs],
                            np.diff(log_e)[actual_year_pairs]))
    # Independence conditional on the margins of the observed count table.
    # Annual totals and column totals across each phase both stay fixed.
    exact = random_table.rvs(totals, pooled, size=DRAWS, method='patefield',
                             random_state=rng)
    assert np.all(exact.sum(axis=2) == totals)
    assert np.all(exact.sum(axis=1) == pooled)
    sims = {'fixed_year_and_colony_margins':
            null_summary(slopes(log_n, log_effective(exact)), obs)}

    # Sensitivity: per-unit, per-year independent gamma multiplicative weights.
    # Center at the pooled count shares; renormalize and hold year totals exact.
    # This perturbs annual *relative* shares, not calibrated aerial count errors.
    p = pooled / pooled.sum()
    for cv in (0.1, 0.2):
        shape = 1 / cv ** 2
        factors = rng.gamma(shape, 1 / shape, size=(DRAWS, *mat.shape))
        probs = p * factors
        probs /= probs.sum(axis=-1, keepdims=True)
        sim = rng.multinomial(totals, probs)
        assert np.all(sim.sum(axis=2) == totals)
        sims[f'conditional_gamma_cv{int(cv * 100)}'] = null_summary(
            slopes(log_n, log_effective(sim)), obs)

    omitted = [float(slopes(np.delete(log_n, i), np.delete(log_e, i)))
               for i in range(len(years))]
    return {'n_years': len(years), 'exact_calendar_annual_changes':
            int(actual_year_pairs.sum()), 'kappa': obs,
            'delta_logE_vs_delta_logN_slope': adjacent,
            'leave_one_year_out_kappa_range': [min(omitted), max(omitted)],
            'sign_reversals_by_omitted_year': {int(year): value
                for year, value in zip(years, omitted)
                if np.sign(value) != np.sign(obs)},
            'nulls': sims}


def main():
    path = ROOT / 'ross_island_v2_frozen_counts.csv'
    raw = path.read_bytes()
    blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    assert blob == SOURCE_BLOB
    with path.open() as f:
        data = csv.reader(f)
        assert next(data) == EXPECTED
        dat = np.array([[int(x) for x in row] for row in data])
    receipt = json.loads((ROOT / 'ross_v2_receipt.json').read_text())
    assert np.all(np.diff(dat[:, 0]) > 0) and np.all(dat[:, 1:] >= 0)
    rng = np.random.default_rng(SEED)
    out = {'source_doi': receipt['source_doi'], 'source_blob': blob, 'seed': SEED,
           'draws': DRAWS, 'phases': {}}
    for phase in ('decline', 'recovery'):
        years = np.array(receipt[phase]['years'])
        sample = dat[np.isin(dat[:, 0], years)]
        assert np.array_equal(sample[:, 0], years)
        fine = sample[:, 1:]
        colonies = np.stack((fine[:, 0], fine[:, 1:4].sum(axis=1),
                             fine[:, 4:].sum(axis=1)), axis=1)
        assert np.array_equal(colonies.sum(axis=1), fine.sum(axis=1))
        result = {}
        for grain, mat in [('3', colonies), ('6', fine)]:
            result[grain] = compare(mat, years, rng)
            np.testing.assert_allclose(result[grain]['kappa'],
                                       receipt[phase][f'kappa{grain}_secondary'],
                                       atol=1e-12, rtol=0)
            for idx, name in [(0, 'start'), (-1, 'end')]:
                np.testing.assert_allclose(np.exp(log_effective(mat[idx])),
                                           receipt[phase][name][f'E{grain}'],
                                           atol=1e-12, rtol=0)
        out['phases'][phase] = result
    (ROOT / 'ross_basin_result.json').write_text(json.dumps(out, indent=2) + '\n')


if __name__ == '__main__':
    main()
