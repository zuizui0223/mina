"""Pinned settlement CSV support only. No climate–settlement estimates.
Use explicit colname (documented colony), species and sYY-YY seasons.
Do not guess camera ID from the Zenodo description's absent camname3 field.
Audit candidate identifiers and date encoding; only count date presence.
Map source coordinates to the exact existing frame; no nearest-coast snap.
"""
import io,json,hashlib,re,sys,zipfile
from pathlib import Path
import numpy as np,pandas as pd
from pyproj import Transformer
from settlement_zenodo_source_audit import fetch
URL="https://zenodo.org/api/records/17642754/files/Curated_lat_AllenvironTempIceProd.csv/content"
PIN="9d1f2ea8219eeff86cb76933e49a72d64bfbeccf4058f824a57f794602237d58"
FRAME_PIN="13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060"
def main(frame,out):
    out.mkdir(exist_ok=True,parents=True)
    raw,receipt=fetch(URL)
    assert receipt["sha256"]==PIN and len(raw)==99275 and hashlib.md5(raw).hexdigest()=="dda98458f37bb913f46e8e94c900d366"
    d=pd.read_csv(io.BytesIO(raw),dtype=str)
    assert len(d)==288 and set(d.species)=={"Adelie","Chinstrap","Gentoo"}
    for c in ["colname","cam","camname","colname2","colname3","camseason","season","front","model","species"]:
        d[c]=d[c].str.strip()
    groups={}
    for k in ["cam","camname","colname","colname2","colname3","camseason","front","model"]:
        v=d[k].value_counts(dropna=False)
        groups[k]={"unique":int(d[k].nunique()),"missing":int(d[k].isna().sum()),"counts":{str(x):int(n) for x,n in v.items()}}
    season=d.season.str.extract(r"^s(\d{2})-(\d{2})$")
    assert season.notna().all().all()
    start=2000+season[0].astype(int)
    assert (season[1].astype(int)==(start+1)%100).all() and set(start)==set(range(2011,2022))
    d["start"]=start
    dates=d.settlement.str.strip()
    numeric=pd.to_numeric(dates,errors="coerce")
    # Report encoding and range checks, not response values or associations.
    enc={"nonmissing":int(dates.notna().sum()),"numeric":int(numeric.notna().sum()),"integer":int((numeric.notna()&(numeric%1==0)).sum()),
         "numeric_in_1_366":int(numeric.between(1,366).sum()),"numeric_in_244_366":int(numeric.between(244,366).sum()),
         "pattern_counts":{str(x):int(n) for x,n in dates.str.replace(r"\d","D",regex=True).value_counts().items()},
         "limits":"Numeric range and pattern only; no inferred calendar conversion. Confirm encoding from source or publication."}
    keys=["colname","species","start"]
    cand={}
    for c in ["camname","colname3","camseason"]:
        k=[c,"species","start"]
        cand[c]={"distinct":int(d[k].drop_duplicates().shape[0]),"duplicated_rows":int(d.duplicated(k,keep=False).sum()),"cross_colony":int((d.groupby(c,dropna=False).colname.nunique()>1).sum()),"cross_species":int((d.groupby(c,dropna=False).species.nunique()>1).sum())}
    d["latitude"]=pd.to_numeric(d.lat,errors="coerce");d["longitude"]=pd.to_numeric(d.long,errors="coerce")
    good=d.latitude.between(-90,90)&d.longitude.between(-180,180)
    assert good.all()
    frame_bytes=frame.read_bytes();assert hashlib.sha256(frame_bytes).hexdigest()==FRAME_PIN
    with zipfile.ZipFile(io.BytesIO(frame_bytes)) as z:f=pd.read_csv(z.open("opportunity_tiles.csv")).query("band_km==5")
    assert len(f)==1722 and f.tile.is_unique
    tr=Transformer.from_crs(4326,3031,always_xy=True)
    x,y=tr.transform(d.longitude.to_numpy(),d.latitude.to_numpy())
    col=np.floor((np.asarray(x)+3500000)/10000).astype(int);row=np.floor((3500000-np.asarray(y))/10000).astype(int)
    d["tile"]=np.where((col>=0)&(col<700)&(row>=0)&(row<700),700*row+col,-1)
    d=d.merge(f[["tile","block"]],on="tile",how="left",validate="many_to_one")
    d["core"]=d.latitude<=-60
    rows=[]
    for (site,sp,y),g in d.groupby(keys,dropna=False):
        rows.append(dict(colony=str(site),species=sp,start=int(y),n_rows=len(g),candidate_cameras=int(g.camname.nunique()),all_core=bool(g.core.all()),all_on_frame=bool(g.block.notna().all()),blocks=sorted(map(str,g.block.dropna().unique())),settlement_nonmissing=int(g.settlement.notna().sum())))
    eligible=[r for r in rows if r["all_core"] and r["all_on_frame"] and len(r["blocks"])==1 and r["settlement_nonmissing"]==r["n_rows"]]
    e=pd.DataFrame(eligible)
    if len(e):
        count=e.groupby(["colony","species"]).start.nunique();use=set(count[count>=3].index)
        rep=[r for r in eligible if (r["colony"],r["species"]) in use]
        blocks=sorted({b for r in rep for b in r["blocks"]})
        history=[dict(colony=c,species=s,n_years=int(n)) for (c,s),n in count.items()]
    else:rep=[];blocks=[];history=[]
    result=dict(status="SUPPORT_UPPER_BOUND_ONLY",receipt=receipt,n_rows=len(d),paper_camera_seasons=277,row_count_difference=len(d)-277,
        exact_duplicate_rows=int(d.duplicated().sum()),identifiers=groups,camera_identifier_diagnostics=cand,
        documented_camera_id_present="camname3" in d,encoding=enc,
        all_colony_species_years=len(rows),all_colonies=int(d.colname.nunique()),core_rows=int(d.core.sum()),core_on_frame_rows=int((d.core&d.block.notna()).sum()),
        eligible_colony_species_years=len(eligible),repeated_colony_species_years=len(rep),repeated_colonies=len({r["colony"] for r in rep}),repeated_histories=len({(r["colony"],r["species"]) for r in rep}),
        repeated_blocks=blocks,repeated_block_count=len(blocks),five_block_support_upper_bound=len(blocks)>=5,histories=history,
        covariate_nonmissing={k:int(pd.to_numeric(d[k],errors="coerce").notna().sum()) for k in ["tmedian_8","dazoct","spgmedian","mdn_veintewin","mdn_cinconpp"]},
        limits="Source colname geography, no outcome association. Upper bound before camera/date reconciliation, physical common support and antecedent date checks. Sites are not independent regions.")
    (out/"result.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
    (out/"support.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    print("SETTLEMENT_GEOGRAPHIC_SUPPORT",json.dumps(result,ensure_ascii=True),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:3]))
