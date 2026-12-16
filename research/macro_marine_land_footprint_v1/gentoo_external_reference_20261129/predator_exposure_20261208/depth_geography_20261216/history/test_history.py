"""Offline, wholly synthetic test suite. Files live only in a temporary directory."""
import csv
from datetime import datetime
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from scipy.io import netcdf_file
import history as h

LEVELS = [.494,1.54,2.65,3.82,5.08,6.44,7.93,9.57,11.4,13.47,15.81,18.5,
          21.6,25.21,29.44,34.43,40.34,47.37,55.76,65.81,77.85,92.33]


def fixture(path, site, missing=False):
    y, x = h.SITES[site]
    times = [(datetime(a, b, 15)-datetime(1990, 1, 1)).days for a, b in h.MONTHS]
    if missing:
        times.pop()
    axes = [times, LEVELS, (round(y*12)+np.arange(-12,13))/12,
            (round(x*12)+np.arange(-28,29))/12]
    with netcdf_file(path, "w") as d:
        for name, vals in zip(h.DIMS, axes):
            d.createDimension(name, len(vals))
            var = d.createVariable(name, "f8", (name,))
            var[:] = vals
        d.variables["time"].units = "days since 1990-01-01 00:00:00"
        for i, name in enumerate(["thetao", "so"]):
            v = d.createVariable(name, 'i2', h.DIMS)
            v.standard_name = ["sea_water_potential_temperature", "sea_water_salinity"][i]
            v.units = ["degrees_C", "1e-3"][i]
            v.scale_factor = np.float64(.01)
            v.add_offset = np.float64([0, 33][i])
            v._FillValue = np.int16(-32767)
            raw = np.full(v.shape, -32767, dtype=np.int16)
            for t in range(len(times)):
                anomaly = [1,-1][(t//3) % 2]
                for k in range(12):
                    row, col = 9 + k//4, 30 + k%4
                    base = 100*(k % 2)
                    raw[t,:,row,col] = base + anomaly
                    if site=='GOPT' and t>=60:
                        if i==1:
                            raw[t,0,row,col] = 100-base+anomaly
                        raw[t,13:15,row,col] = 300 + anomaly
            if i==0:
                raw[0,14,9,30] = -32767
            v[:] = raw


class TestPilot(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root/'gopt.nc', root/'bisc.nc'
            fixture(a,'GOPT')
            fixture(b,'BISC')
            out = root/'result'
            subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('history.py')),
                            '--gopt', str(a), '--bisc', str(b), '--out', str(out), '--synthetic'],check=True)
            audit = json.loads((out/'support.json').read_text())
            self.assertEqual(audit['input_kind'], 'synthetic')
            self.assertEqual(audit['GOPT']['n_complete'],11)
            with (out/'summary.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),12)
            for row in rows[:6]:
                expected = dict(GOPT=100, BISC=0, POOLED=50)[row['site']]
                self.assertAlmostEqual(float(row['support_pct']),100)
                self.assertAlmostEqual(float(row['mid_split_paired_pct']),0)
                for k in ['late_minus_mid_pp','late_split_paired_pct',
                          'late_rescue_all_pct','late_lower_minus_upper_pp']:
                    self.assertAlmostEqual(float(row[k]),expected)
            self.assertAlmostEqual(float(rows[0]['T_C']),.01*np.sqrt(10/9))
            self.assertAlmostEqual(float(rows[0]['S_psu']),.01*np.sqrt(10/9))
            data, _ = h.load(a,'GOPT')
            self.assertAlmostEqual(data[0][0,0,0,0,1],34.01)
            self.assertAlmostEqual(data[1].sum(),1)
            self.assertGreater(np.ptp(data[1]),0)
            if shutil.which('gdalmdimtranslate'):
                packed = root/'packed.nc'
                subprocess.run(['gdalmdimtranslate','--quiet','-of','netCDF','-co',
                                'FORMAT=NC4',str(a),str(packed)],check=True)
                self.assertEqual(packed.read_bytes()[:4],b'\x89HDF')
                converted, _ = h.load(packed,'GOPT')
                np.testing.assert_allclose(data[0],converted[0])
            with self.assertRaisesRegex(ValueError, "incomplete 100 km"):
                h.load(a,'BISC')
            fixture(b,'BISC',True)
            with self.assertRaisesRegex(ValueError, "missing DJF"):
                h.load(b,'BISC')

    def test_ratio_and_zero_support(self):
        row = dict(support=0.0)
        for label in ['mid','late']:
            row.update({label+'_'+k:0.0 for k in ('num','split','rescue','lower','upper')})
        self.assertIsNone(h.summarize([row])['late_minus_mid_pp'])
        mixed = [dict(row,support=.2, late_num=.2),dict(row,support=.8)]
        self.assertAlmostEqual(h.summarize(mixed)['late_minus_mid_pp'],20)

    def test_brute_force(self):
        rng = np.random.default_rng(461)
        q = rng.normal(size=(75,2))
        vals = rng.normal(size=(3,50,2))
        vals[1,:4,:] = np.nan
        tol = np.array([.22,.07])
        keep = [any(abs(t-x)<=tol[0] and abs(s-y)<=tol[1] for x,y in vals.reshape(-1,2)) for t,s in q]
        np.testing.assert_array_equal(h.hit(q,vals,tol),keep)

if __name__ == "__main__":
    unittest.main()
