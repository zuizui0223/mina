"""Apply the 20 December exploratory Signy revision to the GCB-08 review files."""
import hashlib,json
from pathlib import Path
import docx
from docx.shared import Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

root=Path(__file__).resolve().parent
raw=(root/'B2_report.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='9cb8dc1278e465b807594bc528cd10cf6f46e50bb7dfe9fd2a51e3de3371beb8'
report=json.loads(raw)
a,b=report['scenarios']
assert [r['added_hours'] for r in (a,b)]==[0,3]
assert [r['counts'][0] for r in (a,b)]==[407,380]
assert all(r['direction']=='unresolved' for r in (a,b))
def fmt(x,n=2):
    return f'{x:.{n}f}'.replace('-','−')
def ci(r):
    return ' to '.join(fmt(x) for x in r['interval'])
def open_doc(name):
    path=root/f'mina_GCB_{name}.docx'
    d=docx.Document(path)
    for sec in d.sections:
        for h in sec.header.paragraphs:
            for r in h.runs:
                r.text=r.text.replace('08     •','08r1   •').replace('08   •','08r1 •')
    return path,d,d.paragraphs

path,d,p=open_doc('manuscript')
assert p[60].text.startswith('Penguins fed') and p[82].text.startswith('The depth at which')
p[3].text=p[3].text.replace('When familiar water disappears at one depth, can they find it by diving deeper nearby?', 'Can deeper water nearby retain familiar conditions?').replace('Whether prey will occupy future matching layers remains unknown.', 'At Signy Island, we found no clear association between daily changes in mixed-layer depth and chinstrap dive depth.').replace('Deeper diving could buffer some losses, but the gap between emissions scenarios persists.', 'Searching deeper left a gap between emissions scenarios. Whether penguins could maintain feeding by diving deeper remains unknown.')
assert len(p[3].text.split())<=250
p[11].text=p[11].text.replace('We then use animal-borne video to ask whether penguins feed within this depth band.', 'Animal-borne video shows where apparent captures occur within dives. At Signy, we also ask whether chinstrap penguins dive deeper on days when the mixed layer deepens.').replace('how much deeper searches can compensate for differences between emissions scenarios','how much extending the search in depth narrows the difference between emissions scenarios')
p[43].insert_paragraph_before('Daily changes in dive depth at Signy',style='Heading 2')
p[43].insert_paragraph_before('In an exploratory analysis, we compared consecutive days within the same chinstrap deployment and ocean grid cell (Trathan et al., 2025a, 2025b). We related changes in median dive maximum across all eligible depths to changes in daily mixed-layer thickness from GLORYS12V1. We adjusted for distance from the first fix, solar time and season. Because the archived timestamps lack a time zone, we treated them as UTC in one analysis and added three hours in another. We resampled deployments and seven-day blocks within seasons after the original pooled procedure failed a design check before estimation (Biology Supplement, section 10).',style='Normal')
p[60].text='Apparent prey captures overlapped the projected recovery depths'
p[64].insert_paragraph_before('At Signy, we could not resolve whether chinstrap penguins dived deeper when the mixed layer deepened. For each 10 m of mixed-layer deepening, the estimated change in median dive maximum was '+fmt(a['m_per_10m'])+' m (95% bootstrap interval '+ci(a)+' m, 407 pairs) under the UTC assumption and '+fmt(b['m_per_10m'])+' m ('+ci(b)+' m, 380 pairs) after a three-hour shift (Tables B6–B7).',style='Normal')
p[83].text='At Signy, the estimated association between daily changes in dive depth and mixed-layer depth changed sign with the assumed time zone. Both intervals were wide enough to include shallower dives as well as dives 3 m deeper per 10 m of mixed-layer deepening. A moving mixed-layer boundary need not coincide with prey or with a particular temperature–salinity combination. Whether birds could maintain prey intake by diving deeper as the ocean changes therefore remains open.'
p[84].insert_paragraph_before('Other Signy records provided limited evidence on fitness consequences. No breeding season with suitable surface observations showed the separate-only matches needed for that comparison (Biology Supplement). The historical atlas estimates were sensitive to spatial coverage. We also found no clear association between dive depth and mass change or nest contents at retrieval.',style='Normal')
p[92].insert_paragraph_before('Daily mixed-layer thickness came from the Copernicus Marine Global Ocean Physics Reanalysis (GLOBAL_MULTIYEAR_PHY_001_030), distributed by NSF NCAR GDEX (https://doi.org/10.5065/3NSD-QP06). The Signy analysis code and aggregate results are in research/signy_b2 at revision 6456804 in zuizui0223/mina (GitHub Actions run 50589081610).',style='Normal')
d.save(path)

path,d,p=open_doc('biology')
assert p[87].text.startswith('9 ') and len(p)==94
def heading(txt):
    h=d.add_heading(txt,1)
    h.paragraph_format.page_break_before=True
def para(txt):
    q=d.add_paragraph(txt)
    q.paragraph_format.space_after=Pt(6)
    q.paragraph_format.line_spacing=1.12
def table(rows,widths):
    t=d.add_table(rows=0,cols=len(widths))
    t.style='Table Grid'
    t.autofit=False
    for col,w in zip(t.columns,widths): col.width=Pt(w)
    for i,row in enumerate(rows):
        rr=t.add_row()
        for cell,w,txt in zip(rr.cells,widths,row):
            cell.width=Pt(w)
            par=cell.paragraphs[0]
            par.paragraph_format.space_after=Pt(4)
            par.paragraph_format.space_before=Pt(4)
            par.paragraph_format.line_spacing=1
            r=par.add_run(str(txt))
            r.font.size=Pt(10)
            r.bold=i==0
            if i==0:
                shade=OxmlElement('w:shd')
                shade.set(qn('w:fill'),'DFEBF0')
                cell._tc.get_or_add_tcPr().append(shade)
heading('10   Daily changes in diving and mixed-layer depth')
para('We asked whether chinstrap penguins at Signy dived deeper as the mixed layer deepened between consecutive days. The analysis included all qualifying dive maxima, irrespective of the 40 to <50 m band. It used the four observed seasons (2011/12, 2013/14, 2015/16 and 2018/19). A deployment need not represent a unique bird.')
d.add_heading('Matching dives to daily ocean conditions',2)
para('We used the Signy GPS and pressure series (Trathan et al., 2025a, 2025b) and the dive rules in section 1. We retained the first tied maximum and its nearest GPS fix within five minutes, more than 2 km and at most 50 km from the initial fix. We assigned each maximum to its nearest GLORYS12V1 grid centre within 6 km (WGS84). We excluded land, missing values and nonpositive thickness without moving the fix to another cell.')
para('We used daily density-defined mixed-layer thickness (mlotst, m) on the 1/12° grid. The NCAR GDEX subsets matched the Copernicus Marine November 2023 release for all selected dates, including two additional dates under the shifted clock. The ocean time coordinate was noon UTC. The BAS timestamps lacked a time zone. We analysed the supplied times as UTC and also shifted both instruments forward three hours, as if recorded in UTC−03. Neither assumption has been confirmed.')
d.add_heading('Paired changes and uncertainty',2)
para('We required at least five dives in the same cell on each of two consecutive days within a deployment. We subtracted the earlier date from the later one, allowing overlapping pairs. We regressed change in median dive maximum on change in mixed-layer thickness per 10 m, with season intercepts and changes in median distance from the initial fix and mean sine and cosine of local solar hour angle. We gave each deployment a total weight of one, divided equally among its pairs. Both depths increase downwards.')
para('Before estimating the association, we found that resampling deployments and seven-day blocks across all seasons left only 8,770 of 9,999 replicates with full rank under the supplied clock. The minimum was 9,500. Some draws lost entire seasons. Only four deployments contributed in 2011/12. We therefore revised the resampling scheme before examining the slopes. We report both timing assumptions as exploratory analyses (B2).')
para('Within each season we independently drew deployments and blocks with replacement at their original counts. We assigned pairs to seven-day blocks by the later date, starting the calendar on 1 January 1970 UTC. We multiplied the original weights by both draw counts and took the 2.5th and 97.5th percentiles of full-rank slopes from 9,999 draws (PCG64 seed 20261218). We did not replace failed draws.')
heading('10   Signy results and sensitivity to timing (continued)')
d.add_heading('Table B6. Change in median dive maximum per 10 m deepening',2)
table([['Time basis','Pairs','Deployments','Blocks','Valid draws','Slope (m)','95% interval (m)']]+[[lab,r['counts'][0],r['counts'][1],r['counts'][5],f"{r['valid']:,}",fmt(r['m_per_10m']),ci(r)] for lab,r in zip(['As UTC','Add 3 h'],[a,b])],[65,40,83,48,72,59,105])
para('Both intervals include zero and +3 m. The two analyses shared 79 deployments and 285 pairs defined by deployment, cell, season and later date. Only 209 pairs contained the same dives on both days under both clocks. The estimates therefore depend on overlapping observations and cannot serve as independent replications.')
d.add_heading('Table B7. Slopes after omitting each season',2)
table([['Season omitted','As UTC (m)','Add 3 h (m)']]+[[k+'/'+str(int(k)+1)[-2:],fmt(a['omit'][k],3),fmt(b['omit'][k],3)] for k in a['omit']],[174,149,149])
para('Each entry is the estimated change in median dive maximum in metres per 10 m of mixed-layer deepening. These point estimates describe sensitivity to individual seasons. Under the supplied clock, 2018/19 contributed 274 of 407 pairs. Omitting this season reversed the sign of the estimate under the three-hour shift.')
d.add_heading('How precisely could we estimate the association?',2)
para('We held the observed predictors and sampling pattern fixed and simulated 2,000 responses for each of four error structures. We used independent errors, shared deployment and block effects, stronger block effects, and serially correlated block effects combined with differences in daily errors. With an illustrative residual standard deviation of 10 m, nominal 95% intervals covered the true common slope in 98.85–99.65% of simulations under the supplied clock and 99.05–99.75% under the shifted clock. Such conservative intervals can obscure an association. These simulations do not establish precision under the unknown error structure of the observations.')
para('We estimated a common slope for these four seasons only. A mixed-layer boundary can move independently of prey and of the temperature–salinity combinations used in the projections. This analysis leaves open whether penguins would follow those combinations or maintain prey intake as the ocean changes.')
d.save(path)

