"""Extract independent programs' chick-provisioning durations and assess season transfer."""
import argparse
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup
from lxml import etree
from scipy.stats import spearmanr

from build_climate import fetch, sha

PLOS = "https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0244298.s002"
HUK = "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7314529/fullTextXML"
PET = "https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2018.00264/full"
def measures(scratch):
    plos=fetch(PLOS,scratch/"s2")
    assert sha(plos)=="689fe2ceeacd12bd917a358796b46c2bcfe969c4222915a5bd10d1376cf18231"
    ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(plos)) as z:
        root=etree.fromstring(z.read("word/document.xml"))
    cells=[["".join(c.xpath(".//w:t/text()",namespaces=ns)) for c in row.xpath("w:tc",namespaces=ns)]
           for row in root.xpath("(//w:tbl)[1]/w:tr",namespaces=ns)]
    assert cells[0][0]=="Bird ID" and "Duration" in cells[0][6]
    # The header uses merged cells; each numeric block in the data has separate mean and SD.
    assert len(cells)==130 and all(len(r)==13 for r in cells[1:])
    bird=pd.DataFrame([dict(bird=r[0],year=int(r[1][:4]),trips=int(r[4]),hours=float(r[7]),
                   start=pd.to_datetime(r[2],dayfirst=True),end=pd.to_datetime(r[3],dayfirst=True)) for r in cells[1:]])
    assert not bird.duplicated(["year","bird"]).any() and bird.trips.sum()==389
    assert bird.hours.gt(0).all() and bird.trips.ge(2).all() and (bird.end>=bird.start).all()
    annual=bird.groupby("year").agg(hours=("hours","mean"),birds=("bird","size"),trips=("trips","sum"),
                    first=("start","min"),last=("end","max")).reset_index()
    annual["program"]="Michelot";annual["site"]="Petrels"
    xml=fetch(HUK,scratch/"hukuro.xml")
    root=etree.fromstring(xml)
    rows=[[c.xpath("string(.)").strip() for c in tr.xpath("th|td")] for tr in root.xpath("(//table-wrap)[1]//tr")]
    years=[int(k[:4]) for k in rows[0][1:]]
    duration=next(r for r in rows if r[0]=="Trip duration (hours)")
    counts=next(r for r in rows if any("trips from" in v for v in r))
    more=[]
    for yr,value,count in zip(years,duration[1:],counts[1:]):
        n,b=map(int,re.search(r"(\d+) trips from (\d+) birds",count).groups())
        more.append(dict(site="Hukuro",program="Watanabe",year=yr,hours=float(value.split()[0]),birds=b,trips=n))
    assert len(more)==4 and sum(r["trips"] for r in more)==507
    html=fetch(PET,scratch/"pointe.payload")
    soup=BeautifulSoup(html,"html.parser")
    for tab in soup.select("table"):
        rows=[[c.get_text(" ",strip=True) for c in tr.select("th,td")] for tr in tab.select("tr")]
        found=[r for r in rows if r[:2]==["Chick-rearing males and females","Trip duration (days)"]]
        if found:
            break
    assert len(found)==1
    assert all(any(v.startswith(str(yr)) for v in rows[0]) for yr in (2013,2015,2016))
    for yr,value in zip([2013,2015,2016],found[0][2:5]):
        n=int(re.search(r"\((\d+)\)",value).group(1))
        more.append(dict(site="Petrels_2018_study",program="Ropert-Coudert",year=yr,
                         hours=24*float(value.split()[0]),birds=n,trips=None))
    bio=pd.concat([annual,pd.DataFrame(more)],ignore_index=True)
    assert not bio.duplicated(["program","year"]).any()
    return bio,{str(k):sha(v) for k,v in [(PLOS,plos),(HUK,xml),(PET,html)]}

def predict(train,test,features):
    y=np.log(train.hours.to_numpy())
    if not features:
        return y.mean()
    x=train[features].to_numpy(); delta=test[features].to_numpy(dtype=float)-x.mean(axis=0)
    s=x.std(axis=0); good=s>1e-12
    mat=(x[:,good]-x[:,good].mean(axis=0))/s[good]
    beta=np.linalg.solve(mat.T@mat+np.eye(int(good.sum())),mat.T@(y-y.mean()))
    return float(y.mean()+(delta[good]/s[good])@beta)

def check(scratch,out):
    bio,hashes=measures(scratch)
    physical=pd.read_csv(out/"physical_seasons.csv")
    climate=physical.loc[physical.multiplier==1,["site","year","local_sic","compound_unmatched","local_temperature","local_salinity"]]
    panel=bio.merge(climate,on=["site","year"],how="left",validate="many_to_one")
    panel.to_csv(out/"survey_seasons.csv",index=False)
    models={"mean":[],"ice":["local_sic"],"ice_compound":["local_sic","compound_unmatched"]}
    predictions=[]; summary=[]
    for pg,grp in panel.groupby("program"):
        g=grp.dropna(subset=["local_sic","compound_unmatched"]).copy()
        if len(g)<4 or pg=="Ropert-Coudert":
            continue
        for i,v in g.iterrows():
            train=g.drop(i)
            row=dict(program=pg,year=int(v.year),hours=v.hours)
            for model,features in models.items():
                lp=predict(train,v,features)
                row[model+"_predicted_hours"]=np.exp(lp)
                row[model+"_absolute_log_error"]=abs(lp-np.log(v.hours))
            predictions.append(row)
        f=pd.DataFrame([v for v in predictions if v["program"]==pg])
        err={k:float(f[k+"_absolute_log_error"].mean()) for k in models}
        def corr(col):
            if g[col].nunique()<2: return None
            return float(spearmanr(g[col],g.hours).statistic)
        summary.append(dict(program=pg,site=g.site.iloc[0],seasons=len(g),compound_nonzero=int(g.compound_unmatched.gt(0).sum()),
                       rho_ice=corr("local_sic"),rho_compound=corr("compound_unmatched"),**err,
                       lower_error_with_compound=err["ice"]-err["ice_compound"],
                       folds_improved=int((f.ice_compound_absolute_log_error<f.ice_absolute_log_error-1e-10).sum())))
    pd.DataFrame(predictions).to_csv(out/"held_seasons.csv",index=False)
    (out/"scores.json").write_text(json.dumps({"sources":hashes,"sites":summary},indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("scratch","out"):parser.add_argument(name,type=Path)
    a=parser.parse_args()
    check(a.scratch,a.out)
