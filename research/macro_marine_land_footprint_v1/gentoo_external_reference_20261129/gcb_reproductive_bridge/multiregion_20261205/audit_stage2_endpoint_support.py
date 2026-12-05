"""Outcome-blind stage-2 source support. No count values or reproduction estimates exported."""
import csv,hashlib,io,json,re,sys,zipfile,datetime as dt
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from audit_reproductive_sources import get
WINDOW=set(range(2005,2019))
def present(s):
    return str(s).strip().lower() not in ('','na','nan','none','null','n/a','-','nan','32767','9223372036854775807')
def split_season(v):
    m=re.fullmatch(r'((?:19|20)\d{2})\s*[-/]\s*(\d{2}|\d{4})',str(v).strip())
    if not m:return None
    y=int(m[1]);z=int(m[2])
    return y if (z==y+1 if len(m[2])==4 else z==(y+1)%100) else None
def date(s,iso_only=False):
    s=str(s).strip()
    for fmt in (['%Y-%m-%d'] if iso_only else ['%Y-%m-%d','%d/%m/%Y','%d-%b-%Y','%d-%m-%Y','%d/%m/%y','%d-%b-%y']):
        try:
            # Fail closed for ambiguous partial dates; day/month is BAS format.
            return dt.datetime.strptime(s,fmt).date()
        except ValueError:pass
    return None
def transitions(ys):
    ys=set(ys);return sorted(y for y in ys if y-1 in ys)
def signy():
    b,r=get('https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=daf2c4fd-c1e3-4e65-851f-d11f02c5b69d&output=zip.tree')
    if b is None:return dict(status='ACCESS_HOLD',receipt=r)
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        names=[n for n in z.namelist() if Path(n).name.lower()=='signy_adelie_breeding_success.csv'];assert len(names)==1
        raw=z.read(names[0]);sha=hashlib.sha256(raw).hexdigest()
        assert sha=='585f87928ed64d8982ef5bd86d8a785c38df65c39223d88ec17425854c786d62',sha
    rows=csv.reader(io.StringIO(raw.decode('utf-8-sig',errors='strict')));h=[s.strip().lower() for s in next(rows)];assert h[-1]=='comments'
    required=['season','colony','date_pair_count','total_number_pairs_with_eggs','date_fledgling_count','total_number_of_fledglings']
    assert set(required)<=set(h),h
    overflow=0;data=[]
    for row in rows:
        if not any(s.strip() for s in row):continue
        if len(row)>len(h):row=row[:len(h)-1]+[','.join(row[len(h)-1:])];overflow+=1
        assert len(row)==len(h)
        d=dict(zip(h,row));y=split_season(d['season'])
        if y not in WINDOW:continue
        site=d['colony'].strip()
        if not site:continue
        pa=date(d['date_pair_count']);fl=date(d['date_fledgling_count'])
        checks={'pair_with_eggs_present':present(d['total_number_pairs_with_eggs']),
                'fledgling_present':present(d['total_number_of_fledglings']),
                'pair_date_valid':pa is not None and pa.year==y and pa.month in (11,12),
                'fledgling_date_valid':fl is not None and fl.year==y+1 and fl.month in (1,2)}
        data.append(dict(site=site,season_start=y,**checks,comment_present=present(d['comments'])))
    d=pd.DataFrame(data);k=['site','season_start'];dup=d.duplicated(k,keep=False)
    checks=['pair_with_eggs_present','fledgling_present','pair_date_valid','fledgling_date_valid']
    d['candidate']=d[checks].all(axis=1)&~dup
    s=[]
    for site,t in d[d.candidate].groupby('site'):
        ys=sorted(t.season_start.unique().tolist());s.append(dict(site=site,pooled='+' in site,years=ys,adjacent_years=transitions(ys),adjacent_count=len(transitions(ys))))
    union=sorted({y for a in s if not a['pooled'] for y in a['adjacent_years']})
    return dict(status='STRUCTURAL_SUPPORT_ONLY',receipt=r,member_sha256=sha,overflow_comment_rows=overflow,calendar_rows=len(d),duplicate_key_rows=int(dup.sum()),missing_or_bad={c:int((~d[c]).sum()) for c in checks},candidate_rows=int(d.candidate.sum()),atomic_candidate_rows=int((d.candidate&~d.site.str.contains('+',regex=False)).sum()),atomic_adjacent_year_union=union,atomic_adjacent_year_count=len(union),sites=s,limits='No count magnitudes checked. Stable footprints, comments and matched environment still unverified.')
def palmer():
    base='https://pallter-data.marine.rutgers.edu/erddap/tabledap/AdeliePenguinReproductionSuccess'
    b,r=get(base+'.das')
    if b is None:return dict(status='ACCESS_HOLD',receipt=r)
    t=b.decode('utf-8',errors='replace')
    fields=re.findall(r'^\s*(egg[12]_(?:lay|loss)_date|chick[12]_(?:hatch|loss|creche)_date|notes)\s*\{',t,re.M)
    return dict(status='SCHEMA_HOLD_ZERO_AND_FATE_SEMANTICS',receipt=r,event_fields=sorted(set(fields)),all_dates_present_in_schema=len(set(fields))==11,custom_epoch_in_das=bool(re.search(r'October\s+1\s+(?:was|represented|is)',t,re.I)),related_paper_doi='10.1002/ece3.5481',limits='Only schema read. No nest outcome/fate values obtained. Zero and single-egg/follow-up semantics need verification.')
def local_name(s):return s.rsplit('}',1)[-1].rsplit('/',1)[-1]
def table(z,node):
    ns=lambda n:local_name(n.tag)
    files=next(x for x in node if ns(x)=='files')
    name=next(x for x in files if ns(x)=='location').text
    loc=z.read(name).decode(node.attrib.get('encoding','UTF-8'),errors='strict').lstrip('\ufeff')
    delim=node.attrib.get('fieldsTerminatedBy','\t').replace(r'\t','\t')
    quote=node.attrib.get('fieldsEnclosedBy','"')
    rows=csv.reader(io.StringIO(loc),delimiter=delim,quotechar=quote if len(quote)==1 else '"')
    for _ in range(int(node.attrib.get('ignoreHeaderLines','0'))):next(rows)
    fields={int(x.attrib['index']):local_name(x.attrib['term']) for x in node if ns(x)=='field' and 'index' in x.attrib}
    for x in node:
        if ns(x) in ('id','coreid'):fields[int(x.attrib['index'])]='__'+ns(x)
    defaults={local_name(x.attrib['term']):x.attrib['default'] for x in node if ns(x)=='field' and 'default' in x.attrib and 'index' not in x.attrib}
    a=[{**defaults,**{key:row[i] if i<len(row) else '' for i,key in fields.items()}} for row in rows if any(row)]
    return pd.DataFrame(a),name
def apbp():
    b,r=get('https://ipt.biodiversity.aq/archive.do?r=mapppd_count_data')
    if b is None:return dict(status='ACCESS_HOLD',receipt=r)
    if not zipfile.is_zipfile(io.BytesIO(b)):return dict(status='NOT_ARCHIVE',receipt=r)
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert z.testzip() is None
        meta=ET.fromstring(z.read('meta.xml'));core=[n for n in meta if local_name(n.tag)=='core'];assert len(core)==1
        occ=[n for n in meta if local_name(n.tag)=='extension' and n.attrib.get('rowType','').endswith('/Occurrence')];assert len(occ)==1
        e,ef=table(z,core[0]);o,of=table(z,occ[0])
        schema=dict(event_file=ef,event_columns=list(e),occurrence_file=of,occurrence_columns=list(o),event_rows=len(e),occurrence_rows=len(o))
        required_e={'__id','eventDate','locationID','samplingProtocol','decimalLatitude','decimalLongitude'}
        required_o={'__coreid','scientificName','occurrenceID','organismQuantityType','organismQuantity'}
        if not required_e<=set(e) or not required_o<=set(o):
            return dict(status='SCHEMA_HOLD',receipt=r,schema=schema,missing_event=sorted(required_e-set(e)),missing_occurrence=sorted(required_o-set(o)))
        # Drop magnitudes immediately, retaining presence flags only.
        o['quantity_present']=o.organismQuantity.map(present);o=o.drop(columns=['organismQuantity','individualCount'],errors='ignore')
        assert not e.__id.duplicated().any()
        t=o.merge(e,on=None,left_on='__coreid',right_on='__id',validate='many_to_one',suffixes=('','_event'))
        t=t[t.scientificName.str.strip().str.casefold().eq('pygoscelis adeliae')].copy()
        # Use exact source citation, falling back to the documented eventID citation prefix
        # only if an explicit associatedReferences value is present. Missing source -> hold.
        source='associatedReferences' if 'associatedReferences' in t else 'associatedReferences_event' if 'associatedReferences_event' in t else None
        if source is None:return dict(status='SOURCE_SCHEMA_HOLD',receipt=r,schema=schema)
        # Life stage explicitly recorded or unambiguously last count-type token in occurrenceID.
        stages=t['lifeStage'].str.strip().str.casefold() if 'lifeStage' in t else pd.Series('',index=t.index)
        unit=t.organismQuantityType.str.strip().str.casefold()
        oid=t.occurrenceID.str.casefold()
        # The published data paper documents ADPE/count type in occurrenceID.
        nest=(unit.eq('nests'))&~stages.isin(['chick','juvenile'])
        chick=(unit.eq('individuals'))&(stages.isin(['chick','chicks'])|oid.str.contains(r'(?:^|[^a-z])chicks?(?:[^a-z]|$)',regex=True))
        t['kind']='other';t.loc[nest,'kind']='nest';t.loc[chick,'kind']='chick'
        t['date']=t.eventDate.map(lambda s:date(s,iso_only=True))
        t['year']=t.date.map(lambda d:d.year if d and d.month in (11,12) else d.year-1 if d and d.month in (1,2) else None)
        t['month']=t.date.map(lambda d:d.month if d else None)
        t['source']=t[source].str.strip()
        t['method']=t.samplingProtocol.str.strip()
        # No missing/unidentified sources or methods, no abundance magnitudes.
        mask=t.quantity_present&t['year'].isin(WINDOW)&t.source.map(present)&t.method.map(present)&~t.method.str.lower().isin(['unknown','other','not recorded','unspecified'])&t.locationID.map(present)
        mask&=((t.kind=='nest')&t.month.isin([11,12]))|((t.kind=='chick')&t.month.isin([1,2]))
        v=t[mask].copy()
        k=['locationID','source','method','year']
        a=v.groupby(k+['kind']).size().unstack(fill_value=0).reindex(columns=['nest','chick'],fill_value=0).reset_index()
        elig=a[(a.nest==1)&(a.chick==1)].copy()
        ambiguous=a[(a.nest>0)&(a.chick>0)&~((a.nest==1)&(a.chick==1))]
        records=[]
        for (site,src,method),g in elig.groupby(k[:-1]):
            ys=sorted(g.year.astype(int).unique().tolist());adj=transitions(ys)
            records.append(dict(locationID=site,source=src,method=method,years=ys,adjacent_years=adj,adjacent_count=len(adj)))
        good=[x for x in records if x['adjacent_count']>=6]
        return dict(status='CANDIDATE_SOURCE_DISCOVERY_ONLY',receipt=r,schema=schema,adelie_rows=len(t),
          count_type_records=t.kind.value_counts().to_dict(),strict_date_source_method_candidate_records=len(v),unique_paired_site_source_method_seasons=len(elig),
          ambiguous_both_type_keys=len(ambiguous),paired_series=len(records),six_adjacent_series=len(good),six_adjacent_sites=len({x['locationID'] for x in good}),long_series=good,
          paired_series_inventory=records,limits='Dates, source and method pairing only. Crèche stage, same footprint, source overlap and exact environment are NOT verified. No count values or ratios exported.')
def safe(fn):
    try:return fn()
    except Exception as e:return dict(status='ACCESS_OR_SCHEMA_HOLD',error_type=type(e).__name__,error=str(e)[:180])
def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    sources={k:safe(fn) for k,fn in [('signy',signy),('palmer',palmer),('apbp',apbp)]}
    result=dict(status='OUTCOME_BLIND_STAGE2',sources=sources,focal_values_reported=False,models_fitted=False,eligible_matched_regions_verified=0)
    (out/'stage2_support.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
    for k,v in sources.items():
        # Print candidate source refs only; no biological outcome data.
        summary={x:y for x,y in v.items() if x!='paired_series_inventory'}
        print('STAGE2',k,json.dumps(summary,default=str),flush=True)
if __name__=='__main__':main()
