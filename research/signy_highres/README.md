# Signy 23-trip native-grid sensitivity (20 December 2026)

Question: can a nearby deep-water search compensate for future temperature–salinity mismatch faster than a longer horizontal excursion, when the 10–20 km range is represented by genuinely distinct ocean cells?

## Source and scope
- CESM1.3-HR POP2 ocean, nominal 0.1° (native curvilinear 3600 × 2400 grid; 62 vertical levels), GDEX monthly output, no remapping. Three matching member-003 experiments: [MESACLIP historical](https://gdex.ucar.edu/datasets/d651007/), [iPOGS RCP4.5](https://gdex.ucar.edu/datasets/d651043/), [MESACLIP RCP8.5](https://gdex.ucar.edu/datasets/d651009/).
- Monthly potential temperature and salinity, 1986–2005 vs 2081–2100 DJF climatology. Historical period moved from 1995–2014 so no future-forcing data enter baseline. RCP pathways approximate forcing levels of the SSPs; not identical scenarios. One model/member, so independent sensitivity rather than a replacement of the 13-model ensemble.
- Gourlay Point, Signy. Area-weighted native wet reference cells within 2–100 km, nearest model layer to 30 m; search on native cells within each observed trip's radius and depth. No interpolated pseudo-cells.
- Same 23 primary chinstrap excursions (19 deployments; 3 seasons), exact recorded radius/depth and time-cost code, unchanged 25% expansions and 10 deeper cycles. Primary support >=5 native wet baseline cells; >=2 and >=10 sensitivity, also report added horizontal cells. Native wet common mask by all three experiments. 
- T/S matching normalized by local historical 90th percentile of monthly absolute anomaly from its calendar-month climatology, separately for both variables. Sensitivities half and 1.5x this tolerance, and original coarser CESM2 tolerance. No tolerance specified based on a future outcome.
- Report high-only and shared losses separately, mass recovered and percentage points per added hour; deployment-level median and within-season bootstrap from original paired replay; leave-one-season-out. No significance-driven selection. No raw tracks or personal identifiers in artifacts.
- Native grid does not guarantee coastal bathymetry and circulation are faithfully resolved; model climatologies are opportunity, not prey or feeding success. 
- [Actions replay](https://github.com/zuizui0223/mina/actions/runs/50601200213). GCB-08 unchanged pending data.
