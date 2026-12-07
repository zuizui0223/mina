"""Audit the older Signy combined logger series against the common nest-exit rule."""
import argparse
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from first_submergence import excursions


def clock(value):
    return pd.Timestamp(value, unit="s")


def minute_bound(start, end):
    return (end-start).total_seconds()/60


def analyze(archive):
    with zipfile.ZipFile(archive) as outer:
        inner = io.BytesIO(outer.read(next(name for name in outer.namelist() if name.endswith(".zip"))))
    archive = zipfile.ZipFile(inner)
    files = {Path(name).name: name for name in archive.namelist()}
    meta = pd.read_csv(archive.open(files["Signy_2008_GPS_TDR_metadata.csv"]),encoding="latin1")
    events, audit = [], []
    for _, row in meta.loc[meta.Species.eq("Adelie penguin")].iterrows():
        gps = pd.read_csv(archive.open(files[row.GPS_file_name]))
        gps.columns = gps.columns.str.strip()
        gps = gps.rename(columns={"Latitude1":"Latitude_degrees_north","Longitude1":"Longitude_degrees_east"})
        gps["DateTime"] = pd.to_datetime(gps.Date,format="%d/%m/%Y %H:%M:%S")
        release = pd.to_datetime(row.Release_Datetime,dayfirst=True)
        recapture = pd.to_datetime(row.Recapture_datetime,dayfirst=True)
        gps = gps.loc[gps["No.StelliteUsed"].ge(4) & gps.DateTime.between(release,recapture)]
        gps = gps.drop_duplicates(["DateTime","Latitude_degrees_north","Longitude_degrees_east","Trip"])
        gps = gps.loc[~gps.DateTime.duplicated(keep=False)].sort_values("DateTime").reset_index(drop=True)
        # The flag is publisher supplied. One file omits Land but retains the equivalent Trip flag.
        if "Land" in gps and (gps.Land.eq(1)!=gps.Trip.eq(0)).any():
            raise ValueError("Land and Trip labels disagree for "+row.GPS_file_name)
        dives = pd.read_csv(archive.open(files[row.TDR_file_name]))
        dives["onset"] = pd.to_datetime(dives.begdesc,format="mixed")
        dive_starts=dives.loc[dives.maxdep.ge(5)].sort_values("onset")
        dep=Path(row.GPS_file_name).name.split("GPS")[0]
        previous_wet=gps.Trip.shift().gt(0)
        crossings=gps.index[gps.Trip.gt(0) & ~previous_wet].tolist()
        common={"site":"Signy A43","season":2007,"stage":"guard","deployment":dep}
        for width in (15,125):
            segments=list(excursions(gps,(row.Nest_lon,row.Nest_lat),width))
            audit.append({**common,"core_gap_minutes":width,"gps_retained":len(gps),
                          "dive_events":len(dive_starts),"source_water_periods":len(crossings),
                          "qualified_exits":len(segments)})
            for last,first,end,_return in segments:
                lo,hi,limit=map(clock,(last,first,end))
                baseline_start=lo-pd.Timedelta(minutes=12)
                idx=gps.DateTime.searchsorted(lo)
                during=dive_starts.loc[dive_starts.onset.between(baseline_start,limit)]
                r={**common,"core_gap_minutes":width,"last_core":lo,"first_out":hi,
                   "follow_end":limit,"nest_lat":row.Nest_lat,"nest_lon":row.Nest_lon,
                   "has_land_field":"Land" in gps}
                # Consult the sequence including the preceding core residence, so a bird
                # already wet before the geofence exit is never reset to its next dive.
                if gps.loc[idx,"Trip"]>0:
                    ix=gps.index[(gps.DateTime<=lo)&gps.Trip.eq(gps.loc[idx,"Trip"])].min()
                else:
                    ix=next((i for i in crossings if lo <= gps.DateTime[i] <= limit), None)
                if ix is not None and ix>0 and gps.Trip.iat[ix-1]==0:
                    wetlo,wethi=gps.DateTime.iat[ix-1],gps.DateTime.iat[ix]
                    r.update(last_label_land=wetlo,first_label_sea=wethi,
                             wet_min_lo=minute_bound(hi,wetlo),wet_min_hi=minute_bound(lo,wethi),
                             wet_bracket_min=minute_bound(wetlo,wethi))
                    r["wet_order"]="after exit" if wetlo>=hi else ("before exit" if wethi < lo else "overlaps exit")
                else:
                    r["wet_order"]="unbracketed"
                if not during.empty:
                    first_dive=during.iloc[0]
                    r.update(first_5m_dive=first_dive.onset,max_depth_first_dive_m=first_dive.maxdep,
                             dive_min_lo=minute_bound(hi,first_dive.onset),
                             dive_min_hi=minute_bound(lo,first_dive.onset))
                events.append(r)
    return pd.DataFrame(events),pd.DataFrame(audit)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("publisher_zip",type=Path)
    parser.add_argument("destination",type=Path)
    a=parser.parse_args()
    e,r=analyze(a.publisher_zip)
    e.to_csv(a.destination/"signy_2008_exits.csv",index=False,float_format="%.5f")
    r.to_csv(a.destination/"signy_2008_roster.csv",index=False)
    print(r.groupby("core_gap_minutes").qualified_exits.sum())
    print(e.loc[e.core_gap_minutes.eq(15)].to_string(index=False))
