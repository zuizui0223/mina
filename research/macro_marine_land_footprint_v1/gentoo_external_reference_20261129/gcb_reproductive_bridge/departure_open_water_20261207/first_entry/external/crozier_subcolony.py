"""Recover the mapped weighbridge breeding patch from the Schmidt et al. GIS archive."""
import argparse
import hashlib
from math import hypot
from pathlib import Path

import pandas as pd
import shapefile
from pyproj import Geod, Transformer
from shapely.geometry import shape
from shapely.ops import transform

from crozier_gate import list_public, http

BASE = "croz_all_subcol_boundaries_2014"


def mapped_site(cache):
    filelist=list_public("Schmidt_etal_2021_SciRep")
    files={Path(f["key"]).name:f for f in filelist}
    hashes={}
    for extension in ("shp","shx","dbf","prj"):
        name=BASE+"."+extension
        path=cache/name
        if not path.exists():
            response=http().get(files[name]["url"],timeout=60)
            response.raise_for_status()
            path.write_bytes(response.content)
        hashes[extension+"_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    with shapefile.Reader(str(cache/(BASE+".shp")),encoding="latin1") as reader:
        targets=[f for f in reader.iterShapeRecords() if f.record.subcol.strip().lower()=="wb"]
    if len(targets)!=1: raise ValueError("Expected exactly one named weighbridge subcolony")
    target=targets[0]
    poly=shape(target.shape.__geo_interface__)
    center=poly.centroid
    project=Transformer.from_crs((cache/(BASE+".prj")).read_text(),"EPSG:4326",always_xy=True)
    lon,lat=project.transform(center.x,center.y)
    west,south,east,north=transform(project.transform,poly).bounds
    return dict(id2014=target.record.id2014,subcol=target.record.subcol.strip(),
                lon=lon,lat=lat,area_m2=poly.area,
                max_centroid_vertex_m=max(hypot(x-center.x,y-center.y) for x,y in poly.exterior.coords),
                west=west,south=south,east=east,north=north,
                rounded_paper_distance_m=Geod(ellps="WGS84").inv(169.2,-77.45,lon,lat)[2],**hashes)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    a.cache.mkdir(exist_ok=True,parents=True)
    pd.DataFrame([mapped_site(a.cache)]).to_csv(a.output,index=False)
