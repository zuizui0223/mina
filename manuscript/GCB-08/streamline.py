"""Run after build.py and revise_b2.py. Keep the original figures and references."""
from pathlib import Path
import docx,json
from docx.shared import Pt
root=Path(__file__).parent
def load_doc(key):
    path=root/('mina_GCB_'+key+'.docx')
    d=docx.Document(path)
    for s in d.sections:
        for p in s.header.paragraphs:
            for r in p.runs:
                r.text=r.text.replace('08r1','08r2').replace('DRAFT 08 ','DRAFT 08r2 ')
    return path,d
def edit(d,changes):
    paras=d.paragraphs
    for k,txt in changes.items():
        p=paras[int(k)]
        if txt is None:
            p._element.getparent().remove(p._element)
        else:
            p.text=txt
def words(pp):return sum(len(p.text.split()) for p in pp)
path,d=load_doc('manuscript')
orig=[p.text for p in d.paragraphs]
assert len(orig)==158 and orig[93]=='Data and code availability' and orig[78]=='Discussion'
print('Original abstract and body',len(orig[3].split()),words(d.paragraphs[5:93]))
edit(d,json.loads(r'''{
 "3": "Breeding penguins must return to the nest, which limits how far they can follow a changing ocean. Can they still encounter familiar water by diving deeper near the colony? We searched climate projections for places where historical summer temperature and salinity would occur together by the end of this century. We varied search depth within a fixed radius of breeding areas in the Antarctic Peninsula region and South Orkney Islands. Near Palmer, some combinations disappeared at their original depth but persisted elsewhere in the water column. Under high emissions, 99.9% of those recovered occurred only at greater depths. The nearest matching layer lay about 21 m from the original depth on average. Independent cameras recorded apparent prey captures in a depth band selected after inspecting projections and survey coverage. At Signy Island, we found no clear association between daily changes in mixed-layer depth and dive depth. Across the wider region, applying observed Adélie dive limits left 35.7% of historical combinations unmatched under high emissions and 13.5% under moderate emissions. Even a search to 100 m under high emissions left 17.7% unmatched. Searching deeper could therefore offset only part of the additional physical exposure under high emissions. Whether birds could maintain prey intake remains unknown.",
 "6": "A penguin provisioning a chick can swim farther from the colony or dive deeper nearby. The return trip limits the first option. The second depends on how water properties change with depth and how often the bird can reach those depths. At Signy Island, penguins partition foraging space in both dimensions as breeding progresses (Clewlow et al., 2019). What conditions will remain within reach as the ocean warms?",
 "7": "Surface isotherms are projected to deepen globally, with the sea floor and photic layer setting limits to vertical habitat (Jorda et al., 2020). Studies of thermal exposure and climate velocity have traced temperature changes at depth (Brito-Morales et al., 2020; Santana-Falcón & Séférian, 2022; Gruenburg et al., 2025) and across three dimensions (Rizzi et al., 2026). A bird that encounters a familiar temperature may still encounter different salinity.",
 "8": "Climates can disappear when familiar variables cease to coincide (Ohlemüller et al., 2006; Williams & Jackson, 2007; Mesgaran et al., 2014; Mahony et al., 2017; Lotterhos et al., 2021). Several drivers can also move beyond historical variability together (Henson et al., 2017). Within a bounded marine search (Yegorova et al., 2025), a temperature match and a salinity match may occur kilometres apart or in different layers of the same water column.",
 "9": "Near the northern Antarctic Peninsula, Antarctic krill density covaried with salinity, temperature, shelf position and chlorophyll concentration (Warwick-Evans et al., 2022). Farther west, silverfish larvae were less abundant in warmer years with less sea ice (Corso et al., 2022). These associations vary among prey and life stages. We use coincident temperature and salinity to describe familiar water without assuming that a match predicts feeding success.",
 "10": "We asked how much of the difference in exposure between emissions scenarios persists when a breeding penguin can search deeper within the same radius. Applying one distribution of observed dive limits across breeding areas isolates geographic differences in the ocean that birds would encounter under comparable movement constraints.",
 "11": "We first compare the two scenarios across breeding areas, then locate the layers where familiar water reappears. Separate surveys of krill, dives and apparent prey captures establish whether those depths are used today. Finally, we examine repeated dives and individual trips and place the regional results in the context of surface change around Antarctica.",
 "14": "We extended an initial comparison of 38 breeding tiles after inspecting the coastal and regional results. We fixed geographic coverage rules before scoring the additional tile and dive combinations. We then compared depth gains between scenarios. The prey, movement and feeding analyses were exploratory. We chose the focal depth band after inspecting projections and acoustic coverage at Palmer. We added Cape Crozier after seeing the Ross Sea results with Signy limits. These analyses share data and were not preregistered.",
 "16": "We divided the Antarctic coast into 10-km tiles using the SCAR Antarctic Digital Database (Gerrish, 2020; Gerrish et al., 2026). The coastal analysis covered 1,346 tiles in 27 CMIP6 models (Tables S6–S7).",
 "17": "We aligned model fields to a common summer sampling grid defined from OSI SAF observations (EUMETSAT OSI SAF, 2025). Several sampling locations could map to the same model cell. Biology Supplement section 14 gives coverage and tracking criteria.",
 "23": "We required coverage in all 13 models for both future scenarios and the historical period. Each model had to retain the shallow and near-30-m layers at five or more centres covering at least 80% of the local sampling frame in every summer month. We searched for matches within 100 km at any wet model level down to each deployment’s depth limit, weighting deployments and models equally.",
 "30": "For January and February we grouped the nearest matches into 10-m bands around Palmer Deep Canyon. We pooled recoveries across equally weighted tiles, models and months and tested sensitivity to model weighting (Biology Supplement, section 12).",
 "31": "We compared these depths with daily proportions of acoustic krill swarm centres in early 2020 (Bernard et al., 2025). We selected 40 to <50 m because it contained the largest pooled share of projected recoveries and survey coverage declined below 50 m.",
 "32": "We paired swarm centres with nearby ACROBAT profiles (Statscewich et al., 2024) and compared water at swarm depth with water near 30 m. We repeated the contrast across the same survey area and days (Biology Supplement, section 12).",
 "34": "We matched video annotations from Monroe and Powell to depth at the second of each event (Oosthuizen et al., 2025). We describe events as apparent captures because observers included directed head strikes when prey were hard to see. After inspecting counts, we assessed repeated use, maximum dive depth and rates per minute relative to neighbouring bands (Tables B4–B5).",
 "36": "We paired Signy GPS and pressure records and identified complete dives below approximately 5 m (Biology Supplement, section 1). We required a fix within five minutes of peak pressure. For the depth-band comparison we counted deployments with at least ten maxima at 40 to <50 m, more than 2 km and at most 50 km from the initial fix (Table B1a).",
 "41": "We identified potential foraging excursions between successive returns within 1 km of Gourlay Point, Signy. Excursions had to last at least an hour, reach at least 5 km from the point and meet GPS and pressure coverage criteria (Biology Supplement, section 7).",
 "44": "For Signy chinstraps we related consecutive-day changes in median dive maximum to changes in GLORYS12V1 mixed-layer thickness within deployments and grid cells (Trathan et al., 2025a, 2025b). We tested two clock assumptions and resampled within seasons after pooled resampling failed a feasibility check before estimation (Biology Supplement, section 10).",
 "47": "We compared historical use locations with surrounding waters matched by month and distance from the colony. Records came from Signy (Ratcliffe et al., 2025a, 2025b; Trathan et al., 2025a), Hukuro Cove and Pointe Géologie (Ropert-Coudert et al., 2020), and Svarthamaren (Tarroux, Cherel, et al., 2020; Tarroux, Descamps, et al., 2020).",
 "48": null,
 "49": "The physical supplement gives the surface decomposition, native-depth controls and calibration checks. The regional appendix reports additional geographic, historical and sensitivity analyses. The biology supplement documents deployment selection and tests of alternative sampling rules.",
 "51": "Deeper searches narrowed the difference between emissions scenarios",
 "52": "Across 90 breeding tiles in the Antarctic Peninsula region and South Orkney Islands, the same observed Adélie dive limits left 35.7% of historical combinations unmatched under high emissions and 13.5% under moderate emissions (Fig. 1). Even when we extended the high-emissions search to 100 m, 17.7% remained unmatched. The regional comparison excluded 18 tiles with incomplete model coverage, including all eastern tiles.",
 "53": "Extending the search to 100 m recovered an additional 18.0% of all references under high emissions and 6.2% under moderate emissions. The gain was larger under high emissions in every tile averaged across models and in every model averaged across tiles. Individual model–tile comparisons varied (Biology Supplement, section 11).",
 "54": null,
 "55": "The contrast persisted across Adélie year and breeding-stage groups. It was smaller with chinstrap depth records and smallest with gentoo records. These comparisons hold the ocean fields fixed and do not rank species by vulnerability.",
 "56": "The contribution of depth differed little between searches within 50 and 100 km once we matched the number of model columns available at each radius.",
 "57": "In a separate Ross Sea comparison, the gain was greater under high emissions in all 48 model–tile combinations, whether we used Adélie depth limits from Signy or local records from Cape Crozier (Regional Appendix, Table R1).",
 "58": null,
 "61": "The asymmetry persisted with just one adjacent level available on either side. Of all historical combinations, 11.14% matched only at the lower level and 0.03% only at the upper level under high emissions. Eleven models favoured the lower level and two tied. At 99.87% of weighted lower-only matches, the water was cooler and saltier than at the reference depth in the same future column. The contrast also held under moderate emissions.",
 "62": "Independent observations place the projected depths within feeding range",
 "63": "Near Palmer Deep Canyon, 36.7% of pooled recoveries occurred at 40 to <50 m. The most frequent band shifted with model weighting. Krill swarm centres occurred in this band on every survey day and accounted for an average of 16.6% of daily detections (Fig. 2d,e).",
 "64": "Water at swarm depth was generally cooler and saltier than water near 30 m. The same contrast was equally common across the survey area (Fig. 2f). At Signy, 111 of 150 deployments recorded at least ten dive maxima in this band within 50 km (Fig. 2g). These observations come from separate locations and periods.",
 "65": "At Monroe and Powell, 28 of 34 chinstrap penguins entering the band made apparent captures there on multiple dives. Of all apparent captures in the band, 45.5% occurred on dives reaching at least 50 m. Paired rate comparisons with adjacent bands did not establish a preference (Tables B4–B5).",
 "66": "At Signy, daily changes in chinstrap dive depth showed no clear association with mixed-layer depth. Per 10 m of deepening, slopes were −0.04 m (95% interval −6.10 to 6.06 m) and +0.62 m (−4.53 to 5.21 m) when treating timestamps as UTC and shifting them forward three hours, respectively (Tables B6–B7).",
 "68": "Most Signy deployments recorded repeated dives beyond 50 m within 50 km (Table B1). The contribution of those dives depended on which historical conditions had disappeared from the initial search area.",
 "69": "Under high emissions, a 25% increase in the Adélie depth limit recovered 36.4% of combinations missing only in that scenario. The same proportional increase in radius recovered 8.2%. For combinations missing under both scenarios, the two extensions recovered only 2.4% and 2.5%, respectively, under high emissions. Chinstrap records showed the same pattern (Biology Supplement, Fig. B2 and section 13).",
 "70": "Using depths reached on at least ten dives, Adélie records recovered 42.3% of combinations missing only under high emissions and 7.1% of combinations missing under both scenarios. For chinstraps the corresponding fractions were 38.1% and 5.1% (Fig. 3).",
 "71": null,
 "72": "The contrast persisted when we standardised dive counts and when we sampled consecutive dives to retain temporal clustering. Both procedures reduced estimated recovery (Fig. 4).",
 "74": "Within chinstrap excursions, repeated dives recovered 27.8% of conditions missing only under high emissions and 2.6% of those missing under both scenarios. Drawing the same number of dives across each deployment gave similar estimates. No Adélie excursion met the GPS continuity criterion (Biology Supplement, sections 7 and 13).",
 "76": "Across the Antarctic coast, surface temperature and salinity each retained a match under both scenarios for 87.23% of weighted historical references. Within this set the share matching only in separate locations rose from 2.92% under moderate emissions to 15.77% under high emissions. All 27 models showed an increase (Fig. 5).",
 "77": "The same shift occurred in all eleven panels of observed seabird use and in surrounding waters. It was larger at used positions in only five panels (Fig. 6).",
 "79": "The vertical structure of the ocean matters when a breeding animal must return to a fixed location. Under high emissions, almost every combination recovered away from its original depth reappeared deeper. Even with equal opportunities to search one layer upwards or downwards, the bias persisted. The mean offset of 21 m describes the spacing between model layers that met our criteria. An individual penguin need not travel that distance or follow a sinking parcel of water.",
 "80": "Which conditions reappeared within reach depended on the emissions scenario. After standardising dive counts, repeated dives recovered about a third of the combinations lost only under high emissions, but fewer than one in twenty of those lost under both scenarios. This contrast persisted within individual chinstrap excursions.",
 "81": "Global projections show that surface isotherms deepen as the ocean warms (Jorda et al., 2020). Our results add a constraint for central-place foragers. Even where both properties persist at the surface, their separation can prevent a joint match. Searching the water column adds opportunities for them to coincide. A uniform depth limit of 50 m also yielded a larger gain from extending the search under high emissions.",
 "82": "Regional differences in Antarctic climate and ecosystem change are well documented (Krumhardt et al., 2026). Here, geographic variation was greater in what remained unmatched at 100 m than in the gain from searching deeper. The apparent influence of search radius weakened when we matched the number of model columns. Finer ocean fields will be needed to resolve nearshore foraging.",
 "83": "The tenth-deepest dive provides a practical measure of repeated access between routine depth and the deepest recorded dive. At Signy, much of the gain from a modest depth extension lay within that range. Even so, a search to the full limits of 100 km and 100 m can exceed what an individual bird achieved.",
 "84": "Within excursions, recovery was close to what we expected from the number of dives alone. A GPS return near the colony provides no direct evidence of nest attendance or chick provisioning.",
 "85": "The depth of a capture can differ substantially from the maximum depth of a dive. At Monroe and Powell, assigning events to dive maxima would have placed nearly half the apparent captures in the focal band deeper than they occurred. These observations establish present feeding at relevant depths. The band was chosen after examining the Palmer projections and survey coverage, and its prominence depended on model weighting. The camera records cannot validate prey availability at Palmer or predict where prey will occur later this century.",
 "86": "At Signy, both timing assumptions yielded intervals compatible with shallower dives as well as deeper dives. The mixed-layer boundary can move independently of prey and of the temperature–salinity combinations used in the projections. Our observations leave open how birds respond to a change in the depth of familiar water.",
 "87": "Other Signy comparisons also provided little evidence about feeding or breeding consequences. Historical coverage was limited, and neither mass change nor nest contents at retrieval showed a clear association with dive depth (Biology Supplement, section 2).",
 "88": "Holding dive limits fixed isolates a physical contrast. If behaviour changes with climate, the contrast can change sign. For example, substituting chinstrap records from different years and breeding stages across scenarios reversed it (SR9). This comparison confounds year and stage and cannot predict behavioural change.",
 "89": "The deeper high-emissions search still left more conditions unmatched than the moderate-emissions search under observed Adélie limits. This comparison bounds the contribution of extra depth within the specified radius. It does not quantify a population benefit of reducing emissions.",
 "90": "The Ross Sea comparison retained the direction of the contrast with local dive limits. Shallower starting limits at Cape Crozier left more opportunities to recover conditions before reaching 100 m. Differences in years, recording protocols and breeding stage also limit comparisons between sites.",
 "91": "The same approach could apply to seabirds and seals that return to a breeding site. Each population would require its own dive distribution, travel distances and time budget. The smaller Ross Sea ensemble and missing eastern coverage limit extrapolation across Antarctica.",
 "92": "How far a breeding penguin can travel tells us only part of which water it can reach. Searching deeper recovered many historical combinations, but even the full upper 100 m did not close the gap between emissions scenarios. Simultaneous measurements of prey, water properties and dives could test whether matching layers yield more prey encounters than other layers at comparable depths, distances and times of day."
}'''))
end=next(i for i,p in enumerate(d.paragraphs) if p.text=='Data and code availability')
print('Revised abstract and body',len(d.paragraphs[3].text.split()),words(d.paragraphs[5:end]))
assert len(d.paragraphs[3].text.split())<=210
d.save(path)
path,d=load_doc('cover_letter')
edit(d,json.loads(r'''{
 "3": "A breeding penguin must return to its nest. Within the distance it can travel, a familiar combination of temperature and salinity may disappear at one depth yet persist just below it. Our study asks how much this vertical structure changes estimates of climate exposure for animals that forage from a fixed breeding site.",
 "4": "We held the search radius constant and applied the same observed Adélie dive limits across breeding areas in the Antarctic Peninsula region and South Orkney Islands. Under high emissions, extending the search to 100 m still left 17.7% of historical combinations unmatched. Under moderate emissions, 13.5% remained unmatched even with the original dive limits. Additional depth narrowed the gap between scenarios without closing it.",
 "5": "Why does depth matter? Near Palmer, 99.9% of the combinations recovered away from their original layer under high emissions reappeared only deeper. The nearest match lay about 21 m from that layer on average. Independent animal-borne video shows apparent prey captures at comparable depths. These observations establish present use of that depth range, while future prey availability remains uncertain.",
 "6": "We distinguish physical access from behavioural adjustment. In an exploratory analysis at Signy, two assumptions about the archived time zone both left the association between daily changes in dive depth and mixed-layer depth unresolved.",
 "7": null,
 "8": "For readers of Global Change Biology, the approach offers a way to compare emissions scenarios for seabirds and seals whose breeding duties limit their travel. It also identifies what observations are needed to test whether reaching familiar water helps animals feed."
}'''))
d.save(path)
path,d=load_doc('biology')
assert len(d.paragraphs)==111
def detail(s):
    p=d.add_paragraph(s)
    p.paragraph_format.line_spacing=1.05
    p.paragraph_format.space_after=Pt(6)
    for r in p.runs:r.font.size=Pt(10.5)
def page(title,blocks):
    h=d.add_heading(title,1)
    h.paragraph_format.page_break_before=True
    for label,indices in blocks:
        d.add_heading(label,2)
        for i in indices:detail(orig[i] if isinstance(i,int) else i)
page('11   Regional coverage and depth sensitivity',[
 ('Breeding areas and the Adélie benchmark',[52,53,54]),
 ('Alternative dive limits and search radii',[55,56]),
 ('Ross Sea comparison',[57,58])])
page('12   Linking depth estimates across sites',[
 ('Palmer Deep Canyon',[30,31,32,63]),
 ('Swarm profiles at Palmer and dive maxima at Signy',[64]),
 ('Video observations at Monroe and Powell',[65])])
page('13   Repeated dives and excursion comparisons',[
 ('Observed diving ranges',[68]),
 ('Depth and radius extensions',[69,70,71]),
 ('Sensitivity to observation effort and return trips',[72,74])])
page('14   Antarctic surface comparison',[
 ('Coastal grid and model support',[16,17]),
 ('Tracking records and surrounding waters',[47,48]),
 ('Separation of temperature and salinity matches',[76,77])])
d.save(path)
