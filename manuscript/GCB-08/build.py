from pathlib import Path
import docx, csv
from docx.shared import Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
root=Path(__file__).parent
def read(name):
    with (root/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))
keys='seconds captures positive_seconds dives positive_dives records positive_records'.split()
bands=[[int(row[k]) for k in keys] for row in read('bands')]
assert bands==[[13551,1443,1220,827,262,35,33],[14363,2613,2272,732,370,34,34],[10993,2242,1972,560,297,34,33]]
assert [int(r['captures']) for r in read('site_year')]==[1019,1594]
assert [int(r['captures']) for r in read('sensitivity')]==[2612,2057]
assert max(int(r['captures']) for r in read('records'))==598
rates={r['']:r for r in read('rates')}
assert [int(rates['40'][k]) for k in ['multiple','five','ten']]==[28,18,12]
assert [round(float(rates[k]['pooled']),2) for k in ['30','40','50']]==[6.39,10.92,12.24]
assert [(int(r['events']),int(r['birds'])) for r in read('timing')]==[(2610,33),(2613,34),(2602,33)]
pairs=read('paired')
assert [(r['scope'],r['contrast']) for r in pairs]==[(s,c) for s in ['all','same_dives'] for c in ['shallow','deeper']]
assert all(float(r['low'])<0<float(r['high']) for r in pairs[:2])
assert all(int(r['n'])==34 for r in pairs)
for name in ['manuscript','biology','cover_letter']:
    path='mina_GCB_'+name+'.docx'
    d=docx.Document(root.parent/'GCB-06'/path)
    p=d.paragraphs
    for s in d.sections:
        for h in s.header.paragraphs:
            if '06' in h.text:
                a=h.text.replace('18 DEC 2026','20 DEC 2026').replace('06','08').replace('SIGNY ISLAND','SOUTH ORKNEYS')
                h.runs[0].text=a
                for r in h.runs[1:]: r.text=''
    if name=='manuscript':
        p[3].runs[0].text=p[3].text.split('At Signy Island')[0]+"""In independent camera records from the South Orkneys, 28 of the 34 chinstrap penguins entering this band made apparent prey captures there on multiple dives. Of all apparent captures in the band, 45.5% occurred on dives reaching at least 50 m. Whether prey will occupy future matching layers remains unknown. Across 90 breeding areas,"""+p[3].text.split('Across 90 breeding areas,')[1]
        p[11].runs[0].text=p[11].text.replace('at Signy Island. Finally','at Signy Island. We then use animal-borne video to ask whether penguins feed within this depth band. Finally')
        p[33].insert_paragraph_before('Camera observations of feeding',style='Heading 3')
        p[33].insert_paragraph_before("""We used the previously selected band in an exploratory reanalysis of video annotations from Monroe Island in January 2022 and Powell Island in January 2023 (Oosthuizen et al., 2025). We matched prey captures to corrected depth at one-second intervals for 2,458 dives by 37 chinstrap penguins. We assigned each capture to the depth at that second, so a dive could contribute to several bands. We call these apparent captures because observers also scored directed head strikes when individual prey were hard to see. After inspecting the counts, we examined repeated use across dives, the share of events on dives reaching at least 50 m and apparent captures per minute spent in each band. We compared rates within birds and tested sensitivity to a one-second shift in alignment (Tables B4–B5).""",style='Normal')
        p[58].runs[0].text='Penguins fed within the depth range of projected recovery'
        p[61].insert_paragraph_before("""Of 37 chinstrap penguins filmed at Monroe and Powell, 34 entered the 40 to <50 m band. We recorded 2,613 of 17,513 apparent captures there, across 370 of 732 dives entering the band. Twenty-eight birds showed apparent captures there on at least two dives and 18 on at least five. Of the 2,613 apparent captures, 1,190 (45.5%) occurred on dives reaching at least 50 m. Pooled rates were 6.39, 10.92 and 12.24 apparent captures per minute at 30 to <40, 40 to <50 and 50 to <60 m, respectively. Both paired contrasts with neighbouring bands had intervals spanning zero across all eligible dives (Tables B4–B5).""",style='Normal')
        p[79].runs[0].text="""The depth at which a bird feeds can differ from the deepest point of its dive. At Signy, repeated dive maxima placed the 40 to <50 m band within reach. At Monroe and Powell, grouping feeding events by the deepest point of each dive would have assigned nearly half the apparent captures in this band to deeper water. Repeated use by individual birds places this layer within their present feeding range. Feeding extended across neighbouring layers, and the modelled peak of recovery near Palmer shifted with model weighting. The more consistent feature was the direction of recovery across all 13 models. These separate observations link downward recovery to a depth range that penguins use for feeding. They cannot establish that birds tracked particular temperature–salinity combinations. At Palmer, cooler and saltier conditions were as common across the survey area as near swarms, and acoustic coverage declined below 50 m."""
        p[88].insert_paragraph_before('Video annotations and depth records (Oosthuizen et al., 2025) came from github.com/ChrisOosthuizen/PenguinWiggles, revision 54d3372. The reanalysis uses orkney.R and effort.R in research/signy_camera.',style='Normal')
        p[111].insert_paragraph_before('Oosthuizen, W. C., Schoombie, S., Chimienti, M., Pistorius, P. A., & Lowther, A. D. (2025). Dive wiggles as a proxy of prey consumption in krill-feeding penguins. Journal of Experimental Marine Biology and Ecology, 590, 152115. https://doi.org/10.1016/j.jembe.2025.152115',style=p[110].style)
    if name=='cover_letter':
        p[5].text="""Near Palmer Deep Canyon, 36.7% of pooled recoveries fell at 40 to <50 m, a band selected after examining projections and survey coverage. At Monroe and Powell, 28 of 34 chinstrap penguins entering this band showed apparent captures there on multiple dives. Of all apparent captures in the band, 45.5% occurred on dives reaching at least 50 m. This distinction matters when estimating which parts of a changing water column predators use."""
    if name=='biology':
        p[80].text=p[80].text.replace('No comparison','No Signy comparison')
        h=d.add_heading('8   Feeding depths from animal-borne video',1)
        h.paragraph_format.page_break_before=True
        d.add_paragraph("""We reanalysed published annotations for 25 chinstrap penguins at Monroe Island and 12 at Powell Island (Oosthuizen et al., 2025). The 40 to <50 m band was chosen from the Palmer comparison before this reanalysis. We assigned each second of the corrected depth series to a bird and a published dive interval, excluding surface records. The sums of apparent captures matched the authors’ counts for every dive. Several captures could occur in a second.""")
        d.add_heading('Table B4. Apparent captures at the depth of the event',2)
        t=d.add_table(rows=0,cols=5)
        t.style='Table Grid'
        rows=[['Depth (m)','Seconds','Captures','Dives¹','Birds¹']]
        for i,(sec,n,ps,dives,hit,birds,active) in enumerate(bands):
            rows.append([str(30+i*10)+' to <'+str(40+i*10),f'{sec:,}',f'{n:,}',f'{hit}/{dives}',f'{active}/{birds}'])
        for row in rows:
            for cell,txt in zip(t.add_row().cells,row):
                r=cell.paragraphs[0].add_run(txt)
                r.font.size=Pt(10)
                r.bold=row in [rows[0],rows[2]]
        d.add_paragraph('¹ Dives or birds with an apparent capture in the band divided by those entering it. The same bird or dive may enter several bands. Time in each band varies, so these fractions do not measure preference.')
        d.add_heading('Sensitivity and interpretation',2)
        d.add_paragraph("""At 40 to <50 m, 2,272 seconds contained apparent captures. Monroe contributed 1,019 events and Powell 1,594. The largest individual contribution was 598 (22.9%). Removing seconds containing any dark frames retained 2,612 events. Restricting the band to 41 to <49 m retained 2,057. Directed strikes could be scored without confirmation of ingestion. Visibility also limits the dives available for annotation. Site and year are confounded, and these records provide no concurrent measurements of the water properties at Palmer.""")
        h=d.add_heading('9   Feeding within and beyond the focal band',1)
        h.paragraph_format.page_break_before=True
        d.add_paragraph("""Of 560 dives entering 40 to <50 m and reaching at least 50 m, 240 contained apparent captures within the focal band. These accounted for 1,190 of its 2,613 events (45.5%). Of 34 birds entering the band, 28 had events there on at least two dives, 18 on at least five and 12 on at least ten.""")
        d.add_heading('Table B5. Apparent captures per minute within depth bands',2)
        def table(rows):
            tab=d.add_table(rows=0,cols=len(rows[0]))
            tab.style='Table Grid'
            for i,row in enumerate(rows):
                for cell,txt in zip(tab.add_row().cells,row):
                    par=cell.paragraphs[0]
                    par.paragraph_format.space_after=Pt(3)
                    par.paragraph_format.space_before=Pt(3)
                    r=par.add_run(txt)
                    r.font.size=Pt(10)
                    r.bold=i==0
        table([['Depth (m)','Pooled','Bird mean','Bird median','Omit one bird¹']]+
              [[k+' to <'+str(int(k)+10)]+[format(float(rates[k][a]),'.2f') for a in ['pooled','mean_bird','median_bird']]+[format(float(rates[k]['loo_low']),'.2f')+'–'+format(float(rates[k]['loo_high']),'.2f')] for k in ['30','40','50']])
        d.add_paragraph('¹ Range of pooled rates after dropping each bird in turn. Pooled rates weight birds by time in the band. Individual summaries give equal weight to each bird entering it.')
        d.add_heading('Within-bird differences in apparent captures per minute',2)
        table([['Dive set','Neighbour (m)','Mean difference','95% interval']]+
              [['All eligible' if i<2 else 'All three bands','30 to <40' if i%2==0 else '50 to <60',format(float(r['mean']),'.2f'),format(float(r['low']),'.2f')+' to '+format(float(r['high']),'.2f')] for i,r in enumerate(pairs)])
        d.add_paragraph("""For each of 34 birds entering all three bands, we subtracted the neighbouring rate from the focal rate. We averaged differences equally across birds and resampled birds within site and year for 10,000 bootstrap replicates (percentile intervals). Restricting the comparison to 560 dives entering all three bands selects deeper dives and changes the mix of dive phases. Neither comparison measures preference.""")
        d.add_paragraph("""Shifting assigned depth by one second earlier or later within continuous dive records retained 2,610 and 2,602 events, respectively, in each case from 33 birds. These exploratory shifts illustrate sensitivity to timing uncertainty.""")
    d.save(root/path)
