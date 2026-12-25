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
for name in ['manuscript','biology','cover_letter']:
    path='mina_GCB_'+name+'.docx'
    d=docx.Document(root.parent/'GCB-06'/path)
    p=d.paragraphs
    for s in d.sections:
        for h in s.header.paragraphs:
            if '06' in h.text:
                a=h.text.replace('18 DEC 2026','19 DEC 2026').replace('06','07').replace('SIGNY ISLAND','SOUTH ORKNEYS')
                h.runs[0].text=a
                for r in h.runs[1:]: r.text=''
    if name=='manuscript':
        p[3].runs[0].text=p[3].text.split('At Signy Island')[0]+"""Do penguins feed at these depths? In independent camera records from two South Orkney islands, all 34 chinstrap penguins that entered this band had at least one apparent prey capture there. These observations establish present use of the depth band. Whether prey will occupy future matching layers remains unknown. Across 90 breeding areas,"""+p[3].text.split('Across 90 breeding areas,')[1]
        p[11].runs[0].text=p[11].text.replace('at Signy Island. Finally','at Signy Island. We then use animal-borne video to ask whether penguins feed within this depth band. Finally')
        p[33].insert_paragraph_before('Camera observations of feeding',style='Heading 3')
        p[33].insert_paragraph_before("""We used the previously selected band in an exploratory reanalysis of video annotations from Monroe Island in January 2022 and Powell Island in January 2023 (Oosthuizen et al., 2025). We matched prey captures to corrected depth at one-second intervals for 2,458 dives by 37 chinstrap penguins. We assigned each capture to the depth at that second, so a dive could contribute to several bands. We call these apparent captures because observers also scored directed head strikes when individual prey were hard to see. We compared adjacent bands descriptively (Table B4).""",style='Normal')
        p[58].runs[0].text='Penguins fed within the depth range of projected recovery'
        p[61].insert_paragraph_before("""In the independent video records, 34 of 37 chinstrap penguins entered the 40 to <50 m band. All 34 showed apparent prey captures there. We counted 2,613 of 17,513 apparent captures in this band (14.9%), distributed across 370 of the 732 dives that entered it. Captures also occurred in both adjacent bands (Table B4).""",style='Normal')
        p[79].runs[0].text="""The depth at which a bird feeds can differ from the deepest point of its dive. At Signy, repeated dive maxima placed the 40 to <50 m band within reach. The cameras at Monroe and Powell showed that birds also fed at these depths, as they moved through the water column. Feeding extended across neighbouring layers, and the modelled peak of recovery near Palmer shifted with model weighting. The more consistent feature was the direction of recovery across all 13 models. These separate observations link downward recovery to a depth range that penguins use for feeding. They cannot establish that birds tracked particular temperature–salinity combinations. At Palmer, cooler and saltier conditions were as common across the survey area as near swarms, and acoustic coverage declined below 50 m."""
        p[88].insert_paragraph_before('Video annotations and depth records (Oosthuizen et al., 2025) came from github.com/ChrisOosthuizen/PenguinWiggles, revision 54d3372. The reanalysis is in research/signy_camera/orkney.R.',style='Normal')
        p[111].insert_paragraph_before('Oosthuizen, W. C., Schoombie, S., Chimienti, M., Pistorius, P. A., & Lowther, A. D. (2025). Dive wiggles as a proxy of prey consumption in krill-feeding penguins. Journal of Experimental Marine Biology and Ecology, 590, 152115. https://doi.org/10.1016/j.jembe.2025.152115',style=p[110].style)
    if name=='cover_letter':
        p[5].text="""Near Palmer Deep Canyon, 36.7% of pooled recoveries fell at 40 to <50 m, a band selected after examining projections and acoustic coverage. Krill swarms occurred there on all 12 survey days. Do penguins feed at these depths? In independent camera records from Monroe and Powell islands, all 34 chinstrap penguins that entered this band showed apparent prey captures there. These records connect the vertical structure of projected change to present feeding behaviour across sites."""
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
    d.save(root/path)
