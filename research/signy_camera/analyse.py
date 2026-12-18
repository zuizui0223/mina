"""Descriptive per-dive endpoints, with a separate event-depth gate."""
import csv,json,math,os,re,statistics
from collections import Counter
from pathlib import Path
from source import files,fetch

def column(header,role,options,required=True):
    fixed=os.getenv(role)
    if fixed:
        if fixed not in header:raise ValueError(role)
        return fixed
    candidates=[h for h in header if re.sub('[^a-z0-9]','',h.lower()) in options]
    if len(candidates)==1:return candidates[0]
    if required or candidates:raise ValueError(f'Check data dictionary for {role}: {header}')
    return None

def number(x):
    if x.strip().lower() in ('','na','nan','n/a','null'):return None
    v=float(x)
    if not math.isfinite(v) or v<0:raise ValueError('Check missing codes and units')
    return v

def analyse(rows,expected=770):
    if len(rows)!=expected:raise ValueError('Unexpected dive count')
    h=list(rows[0])
    depth=column(h,'MAX_DEPTH',{'maxdepth','divemaxdepth','maximumdepth','maxdivedepth','divemaximumdepth','maxdepthm','dmax','maximumdivedepth'})
    count=column(h,'CAPTURES',{'krillcaught','numberofpreycaught','preycaught','npreycaught','numberofkrillcaught','numberofpreyitemscaught','nkrillcaught','capturecount','preycaptures','nprey','preycount'})
    bird=column(h,'BIRD',{'bird','birdid','penguinid','animalid','deployment','deploymentid','depid'},False)
    outcome=column(h,'OUTCOME',{'diveoutcome','outcome','krillencounter','encounter'},False)
    event=column(h,'EVENT_DEPTH',{'capturedepth','preycapturedepth','capturedepthm'},False)
    result={'source_rows':len(rows),'fields':dict(depth=depth,count=count,unit=bird,outcome=outcome,event=event)}
    obs=[(number(r[depth]),number(r[count]),r.get(bird),r.get(outcome),number(r[event]) if event else None) for r in rows]
    result['missing_max_depth']=sum(z is None for z,*_ in obs)
    result['positive_event_depth_dive_rows']=None if not event else sum(c is not None and c>0 and e is not None and 40<=e<50 for z,c,b,o,e in obs)
    for name,lo,hi in [('primary',40,50),('shallower',30,40),('deeper',50,60)]:
        band=[v for v in obs if v[0] is not None and lo<=v[0]<hi]
        known=[v for v in band if v[1] is not None]
        def share(a):return sum(v[1]>0 for v in a)/len(a) if a else None
        tab=dict(dives=len(band),missing_counts=len(band)-len(known),positive=sum(v[1]>0 for v in known),fraction=share(known))
        if outcome:tab['encounter_labels']=dict(Counter(v[3] for v in band))
        if bird and known and all(v[2] and v[2].lower()!='na' for v in known):
            units={v[2] for v in known}
            tab['units']=len(units)
            tab['positive_units']=len({v[2] for v in known if v[1]>0})
            if len(units)>1:
                loo=[share([v for v in known if v[2]!=u]) for u in units]
                tab['omit_one_range']=[min(loo),max(loo)]
        result[name]=tab
    return result

if __name__=='__main__':
    fetch()
    raw=Path(files[0][0]).read_bytes()
    try:s=raw.decode('utf-8-sig')
    except UnicodeDecodeError:s=raw.decode('latin1')
    import io
    rows=list(csv.DictReader(io.StringIO(s),dialect=csv.Sniffer().sniff(s[:5000],delimiters=',;\t')))
    print(list(rows[0]))
    report=analyse(rows)
    out=json.dumps(report,ensure_ascii=False,indent=2)
    print(out)
    Path('aggregate.json').write_text(out+'\n')
