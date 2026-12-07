"""Read the public Île des Pétrels trip summary and calculate equal-duration effort rates."""
from pathlib import Path
import hashlib
import argparse
import pandas as pd
import requests

URL = 'https://data.indores.fr/api/access/datafile/24775'
HERE = Path(__file__).resolve().parent

def acquire(cache):
    cache.mkdir(exist_ok=True, parents=True)
    target = cache/'ade_deploy_1998-2024_w_env_bs.tab'
    if not target.exists():
        r = requests.get(URL,timeout=60)
        r.raise_for_status()
        target.write_bytes(r.content)
    frame = pd.read_csv(target,sep='\t')
    dates = pd.to_datetime(frame.start_trip,utc=True)
    hours = (pd.to_datetime(frame.end_trip,utc=True)-dates).dt.total_seconds()/3600
    assert (hours.sub(frame.trip_duration_days*24).abs() < .001).all()
    assert frame.tag_id.is_unique and frame.start_trip.notna().all()
    return pd.DataFrame(dict(site='Petrels', season=frame.year, bird=frame.tag_id, date=dates.dt.strftime('%Y-%m-%d'),
        depart=frame.start_trip, hours=hours, chicks_known=frame.n_chick_equip.isin([1,2]),
        subcolony=frame.colony, chick_age_proxy=frame.departure_rel_hatch_peak,
        feed_h_per_day=frame.daily_time_foraging_sec/3600,
        feed_h=frame.daily_time_foraging_sec/3600*frame.trip_duration_days,
        dive_h_per_day=frame.daily_dive_duration_hrs)),hashlib.sha256(target.read_bytes()).hexdigest()

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('cache',type=Path)
    a=p.parse_args()
    frame,sha=acquire(a.cache)
    frame.to_csv(HERE/'trips.csv',index=False,float_format='%.7f')
    print(len(frame),sha)
