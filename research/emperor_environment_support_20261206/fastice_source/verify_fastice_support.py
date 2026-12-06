#!/usr/bin/env python3
"""Independently verify fast-ice arithmetic, classifications and byte receipts.

Uses only environmental class counts, source metadata and observation-availability
flags. Does not open penguin response values. Python standard library only.
"""
from __future__ import annotations
import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def rows(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def write_csv(path, records):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def check_close(actual, expected):
    if expected is None:
        assert actual == '', (actual, expected)
    else:
        assert math.isclose(float(actual), expected, rel_tol=1e-12, abs_tol=1e-12), (actual, expected)


def run(cache):
    period_rows = rows(ROOT / 'colony_time_fastice_support.csv')
    annual_rows = rows(ROOT / 'colony_calendar_fastice_features.csv')
    groups = collections.defaultdict(list)
    for row in period_rows:
        groups[(row['site_id'], int(row['year']))].append(row)
    annual = {(r['site_id'], int(r['year'])): r for r in annual_rows}
    assert len(annual) == len(annual_rows) == len(groups) == 450
    assert len(period_rows) == 10_800
    assert {year for _, year in groups} == set(range(2009, 2018))
    for (sid, year), periods in groups.items():
        periods.sort(key=lambda r: r['window_start'])
        assert len(periods) == 24
        starts = [dt.date.fromisoformat(r['window_start']) for r in periods]
        ends = [dt.date.fromisoformat(r['window_end_exclusive']) for r in periods]
        assert starts[0] == dt.date(year, 1, 1)
        assert ends[-1] == dt.date(year + 1, 1, 1)
        assert ends[:-1] == starts[1:]
        weights = [(end - start).days for start, end in zip(starts, ends)]
        assert all(int(r['window_days']) == weight for r, weight in zip(periods, weights))
        n_days = (dt.date(year + 1, 1, 1) - dt.date(year, 1, 1)).days
        assert sum(weights) == n_days
        n_cells = int(periods[0]['n_buffer_cells'])
        marine, fast, classified, unrecognized, land = [], [], [], [], []
        for row in periods:
            assert int(row['n_buffer_cells']) == n_cells
            classes = [int(row[f'n_class_{code}']) for code in range(7)]
            assert all(v >= 0 for v in classes)
            n_fast = sum(classes[4:7])
            n_marine = classes[0] + n_fast
            n_land = sum(classes[1:4])
            n_classified = sum(classes)
            n_unknown = n_cells - n_classified
            assert n_unknown >= 0
            assert int(row['n_classified_cells']) == n_classified
            assert int(row['n_unrecognized_or_fill_cells']) == n_unknown
            assert int(row['n_fastice_cells']) == n_fast
            assert int(row['n_marine_cells']) == n_marine
            assert int(row['n_land_or_shelf_cells']) == n_land
            marine.append(n_marine)
            fast.append(n_fast)
            classified.append(n_classified)
            unrecognized.append(n_unknown)
            land.append(n_land)
        usable_days = sum(w for w, n in zip(weights, marine) if n > 0)
        expected = (sum(w * f / m for w, f, m in zip(weights, fast, marine) if m > 0) / usable_days
                    if usable_days else None)
        row = annual[(sid, year)]
        check_close(row['fastice_fraction'], expected)
        check_close(row['valid_time_fraction'], usable_days / n_days)
        check_close(row['valid_space_time_fraction'], sum(w * n for w, n in zip(weights, classified)) / (n_days * n_cells))
        check_close(row['marine_space_time_fraction'], sum(w * n for w, n in zip(weights, marine)) / (n_days * n_cells))
        check_close(row['land_or_shelf_fraction'], sum(w * n for w, n in zip(weights, land)) / (n_days * n_cells))
        assert int(row['support_complete']) == int(all(n > 0 for n in marine) and not any(unrecognized))
        assert int(row['n_time_steps']) == 24 and int(row['geometry_verified']) == 1
        if expected is not None:
            check_close(row['fastice_fraction'], sum(float(row[name]) for name in
                ['fastice_core4_fraction_diagnostic', 'manual_edge5_fraction_diagnostic', 'auto_edge6_fraction_diagnostic']))

    coordinate_rows = rows(ROOT / 'colony_native_grid_validation.csv')
    assert len(coordinate_rows) == 50
    assert all(float(r['working_projection_error_m']) <= 2 for r in coordinate_rows)
    assert all(float(r['colony_to_cell_center_m']) <= 1000 for r in coordinate_rows)
    assert {r['site_id'] for r in coordinate_rows} == {sid for sid, _ in groups}

    range_count, transfer_bytes, input_objects = 0, 0, []
    for year in range(2009, 2018):
        source = json.loads((ROOT / 'yearly' / f'source_receipt_{year}.json').read_text())
        folder = cache / ('fastice_range_cache' if year == 2009 else f'fastice_{year}_range_cache')
        receipts = json.loads((folder / 'range_receipts.json').read_text())
        assert source['http_range_receipts'] == receipts
        assert len({r['etag'] for r in receipts}) == 1
        size = source['source_file_bytes']
        n_bytes = 0
        for receipt in receipts:
            first, last = map(int, re.fullmatch(r'bytes=(\d+)-(\d+)', receipt['range']).groups())
            assert receipt['status'] == 206
            assert receipt['content_range'] == f'bytes {first}-{last}/{size}'
            assert receipt['bytes'] == last - first + 1
            assert receipt['url'] == source['url'] and 'X-Amz-' not in receipt['url']
            path = folder / f'bulk_{first}_{last}.bin'
            if not path.exists():
                assert first % 65536 == 0
                path = folder / f'block_{first // 65536:08d}.bin'
            body = path.read_bytes()
            assert len(body) == receipt['bytes']
            assert hashlib.sha256(body).hexdigest() == receipt['sha256']
            n_bytes += len(body)
        assert n_bytes == source['cumulative_transfer_bytes'] <= 20_000_000
        transfer_bytes += n_bytes
        range_count += len(receipts)
        input_objects.append({'year': year, 'public_url': source['url'], 'source_size_bytes': size,
                              'etag': receipts[0]['etag'], 'n_verified_ranges': len(receipts),
                              'verified_range_bytes': n_bytes})
    assert transfer_bytes <= 200_000_000

    observations = {r['site_id']: r for r in rows(ROOT.parent / 'observation_support' / 'colony_observation_support.csv')}
    physical = {r['site_id']: r for r in rows(ROOT.parent / 'colony_coverage.csv')
                if r['radius_km'] == '100' and r['first_year'] == '2009' and r['last_year'] == '2018'}
    summaries = []
    for sid in sorted(observations):
        values = [annual[(sid, year)] for year in range(2009, 2018)]
        bad_years = [r['year'] for r in values if r['support_complete'] != '1']
        obs8 = observations[sid]['meets_8_observed_years'] == '1'
        phys100 = physical[sid]['passes_physical_screen'] == 'True'
        summaries.append(dict(site_id=sid, site_name=observations[sid]['site_name'],
                              ice_reg=observations[sid]['ice_reg'],
                              n_calendar_years_complete=9-len(bad_years),
                              incomplete_years=';'.join(bad_years),
                              all9_fastice_complete=int(not bad_years),
                              meets8_actual_observation_years=int(obs8),
                              passes100km_ocean_screen=int(phys100),
                              passes_combined_metadata_gate=int(not bad_years and obs8 and phys100)))
    write_csv(ROOT / 'colony_fastice_support_summary.csv', summaries)
    region_summaries = []
    for region in sorted({r['ice_reg'] for r in summaries}):
        values = [r for r in summaries if r['ice_reg'] == region]
        region_summaries.append(dict(ice_reg=region, n_roster_colonies=len(values),
                                    n_all9_fastice_complete=sum(r['all9_fastice_complete'] for r in values),
                                    n_combined_metadata_eligible=sum(r['passes_combined_metadata_gate'] for r in values)))
    write_csv(ROOT / 'region_fastice_support_summary.csv', region_summaries)
    manifest_names = ['public_file_inventory_raw.json', 'calendar_metric_protocol.json',
                      'extract_fastice_support.py', 'probe_fastice_ranges.py', 'verify_fastice_support.py',
                      'colony_calendar_fastice_features.csv', 'colony_time_fastice_support.csv',
                      'colony_native_grid_validation.csv']
    report = dict(status='PASS', no_biological_response_values_opened=True,
                  calendar_groups_recomputed=len(groups), source_windows_verified=len(period_rows),
                  native_colony_coordinate_checks=len(coordinate_rows),
                  n_unknown_class_cells=sum(int(r['n_unrecognized_or_fill_cells']) for r in period_rows),
                  cached_ranges_verified=range_count, transferred_bytes=transfer_bytes,
                  n_all9_fastice_complete=sum(r['all9_fastice_complete'] for r in summaries),
                  n_combined_metadata_eligible=sum(r['passes_combined_metadata_gate'] for r in summaries),
                  excluded_from_prior30=[r['site_id'] for r in summaries if r['meets8_actual_observation_years']
                       and r['passes100km_ocean_screen'] and not r['all9_fastice_complete']],
                  source_objects=input_objects,
                  file_sha256={name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in manifest_names})
    (ROOT / 'verification_report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k not in ['source_objects', 'file_sha256']}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache', type=Path, required=True)
    run(parser.parse_args().cache)
