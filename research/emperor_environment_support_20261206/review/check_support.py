#!/usr/bin/env python3
"""Independent bounded checks; no network and no abundance/area magnitudes."""
from pathlib import Path
import datetime as dt
import hashlib
import importlib.util
import json

import numpy as np
import pandas as pd


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    root = Path(__file__).resolve().parents[1]
    implementation = root / 'audit_environment.py'
    implementation_sha = digest(implementation)
    spec = importlib.util.spec_from_file_location('emperor_physical_audit', implementation)
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)

    rng = np.random.default_rng(20261206)
    lat = rng.uniform(-80, -50, 5000)
    lon = rng.uniform(-180, 180, 5000)
    lat = np.r_[lat, [-79.9, -79.9, -77, -70, -70]]
    lon = np.r_[lon, [179.99, -179.99, 179.99, 0, 0]]
    targets_lat = np.r_[rng.uniform(-80, -50, 55), [-79.9, -77, -70]]
    targets_lon = np.r_[rng.uniform(-180, 180, 55), [-180, -179.99, 0]]
    tree = audit.cKDTree(audit.xyz(lat, lon))
    chosen, nearest_dist = audit.exact_nearest(tree, lat, lon, targets_lat, targets_lon)
    errors = []
    checks = 0
    for k, (a, b) in enumerate(zip(targets_lat, targets_lon)):
        all_dist = audit.distances(a, b, lat, lon)
        errors.append(float(abs(nearest_dist[k] - all_dist.min())))
        assert abs(nearest_dist[k] - all_dist.min()) <= 1e-10
        assert abs(all_dist[chosen[k]] - all_dist.min()) <= 1e-10
        for radius in (25, 50, 100, 200):
            candidates = set(tree.query_ball_point(audit.xyz([a], [b])[0], audit.chord(radius + .001)))
            true_within = set(np.flatnonzero(all_dist <= radius).tolist())
            assert true_within.issubset(candidates), 'Spherical candidate search omitted WGS84 neighbour'
            checks += 1

    # Reconstruct the binary panel from sanitized row-inclusion audit, not from
    # original XLSX biological magnitudes or the author's fitted outputs.
    source = root / 'observation_support'
    records_path = source / 'record_inclusion_audit.csv'
    colony_path = source / 'colony_observation_support.csv'
    records = pd.read_csv(records_path)
    kept = records[records.retained_source_exact]
    observed = kept.groupby(['site_id', 'year']).size().unstack(fill_value=0)
    observed = observed.reindex(columns=range(2009, 2019), fill_value=0) > 0
    summary = pd.read_csv(colony_path).set_index('site_id')
    assert observed.index.equals(summary.index)
    assert np.array_equal(observed.sum(axis=1).to_numpy(), summary.n_observed_years.to_numpy())
    pairs = (observed.iloc[:, :-1].to_numpy() & observed.iloc[:, 1:].to_numpy()).sum(axis=1)
    assert np.array_equal(pairs, summary.n_consecutive_observed_year_pairs.to_numpy())
    assert digest(implementation) == implementation_sha, 'Implementation changed during this check'

    result = {
        'status': 'PASS_SCOPED_INDEPENDENT_CHECKS',
        'checked_at_jst': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(),
        'implementation_sha256': implementation_sha,
        'check_script_sha256': digest(__file__),
        'inputs_sha256': {str(p.relative_to(root)): digest(p) for p in (records_path, colony_path)},
        'geodesic_check': {
            'seed': 20261206,
            'candidate_points': len(lat),
            'targets': len(targets_lat),
            'radius_candidate_checks': checks,
            'radii_km': [25, 50, 100, 200],
            'max_nearest_error_km_against_full_WGS84_enumeration': max(errors),
            'south_polar_dateline_and_duplicate_cases_included': True,
            'scope': 'Synthetic southern latitudes 50 to 80 degrees south; finite sample, not exhaustive proof.'
        },
        'observation_reconstruction': {
            'colonies': len(observed),
            'observed_colony_years': int(observed.to_numpy().sum()),
            'colonies_ge8_observed_years': int((observed.sum(axis=1) >= 8).sum()),
            'consecutive_observed_year_pairs': int(pairs.sum()),
            'scope': 'Independent aggregation from sanitized retained-record flags. Does not independently reread biological magnitudes.'
        },
        'not_checked': [
            'Remote GLORYS chunk decoding against an independent native reader (root task).',
            'Complete real-data nearest-neighbour search against a full million-cell brute-force enumeration.',
            'Foraging accessibility or land/ice-shelf connectivity.',
            'Annual fast-ice availability and salinity observational support.',
            'Ecological model or abundance associations.'
        ]
    }
    out = Path(__file__).with_name('review_checks.json')
    out.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
