# Actual-period demographic stability — 8 December 2026

Executed in the connected JS session, using the exact pinned archived source-derived count tables. Design frozen at 73f55388d974b4032b76d5b25b4078933701634b before covariance results. First attempt stopped on absolute near-zero residual-centering tolerance at Ross large counts; only numerical QA tolerance was made scale-aware (1e-12 relative), not the estimand, source, support, periods or weights. Successful replay: 2304 moment evaluations with direct variance, diagonal/off-diagonal and covariance identities, max normalized centering residual 2.470004876959533e-14, trend orthogonality residual 1.7681395243033457e-16. RESULT.json blob fa687f439a5680250f3a305f68ae821eb9f2ce87; no new raw-source extraction or CI run. Post-result normalization accounting blob 8da67fa52f970ab34b1bcaea038cad679cd01958, exact identities checked across all 15 eligible rows. No p-values.

## Realized full-roster relative annual variation
Ten-calendar-year first/last windows as fixed, Litchfield separate eight-year halves before disappearance, Ross original decline/recovery windows. Annual increments detrended separately by calendar endpoint, sample SD normalized by the observed period mean total; not the SD of proportional annual growth. Raw count CV, detrended count-level CV, aggregate proportional growth SD and support in JSON, not interchangeable with main endpoint. Last column: direction persists under deletion of each single adjacent transition for relative SD/phi, not a CI.

| Panel | Exact adjacent pairs early/late | Mean nests/pairs | Absolute increment SD | Relative increment SD (%) | Phi | SD/phi omit stable |
|---|---:|---:|---:|---:|---:|---|
| Palmer_COR (10) | 9/9 | 564.5→51.7 | 27.20→6.08 | 4.82→11.76 | 0.2088→0.4403 | true/true |
| Palmer_HUM (10) | 9/9 | 832.2→107.6 | 60.49→9.05 | 7.27→8.41 | 0.2730→0.2379 | false/false |
| Palmer_LIT (precollapse) | 7/7 | 418.6→123.5 | 30.67→35.32 | 7.33→28.60 | 0.4956→0.6514 | true/true |
| Signy_ad (10) | 7/8 | 1781.3→1347.3 | 644.18→473.63 | 36.16→35.15 | 0.9416→0.9346 | false/false |
| Signy_ch (10) | 7/8 | 1670.8→900.4 | 204.44→178.24 | 12.24→19.79 | 0.7516→0.6523 | false/false |
| Ross_6 (original) | 14/9 | 183610.2→254778.5 | 29785.45→53972.64 | 16.22→21.18 | 0.7648→0.8106 | false/false |
| Ross_3 (original) | 14/9 | 183610.2→254778.5 | 29785.45→53972.64 | 16.22→21.18 | 0.8827→0.8820 | false/false |

Litchfield main late window 2008–17 has all zero counts, hence relative stability undefined. Twelve-year late window has only one positive-total year, also fails eligibility; no ratio treated as evidence of stability. Pre-collapse comparison 1991–98/1999–2006 is conditional on the observed positive-total phase, separate from main. Four comparable ten-year declining panels: three higher relative SD, one lower; only Cormorant survives all single-transition omissions in that main window, and its 12-year sensitivity loses omission-sign stability. Humble and Signy patterns depend on window; Ross observed relative SD increases but omission signs reverse. Ross two grains have identical aggregate SD by definition; do not count twice.

Relative vs absolute: all four eligible declining panels have smaller absolute detrended annual-count-increment SD in every fixed 8/10/12-year window. Relative variation can still increase as mean count falls. Cormorant mean 564.5→51.7, absolute SD 27.20→6.08, relative SD 4.82→11.76%. Litchfield pre-collapse absolute SD rises 30.67→35.32 and mean falls. Ross mean rises and absolute SD rises more. Observation noise is not calibrated, so relative increase at low abundance cannot distinguish demographic volatility from census error or scale effects. Normalization identity: R=S/M; symmetric ΔR = (S1-S0)(1/M0+1/M1)/2 + (1/M1-1/M0)(S0+S1)/2. This is arithmetic, not a causal population-size effect.

## Separate allocation and relative dynamics
Cross-period corners on strictly positive mean units only. Full-roster relative dynamics of units with an entire period zero cannot be normalized or counterfactually evaluated; no zero filling. Coverage refers to fraction of original period mean total represented by retained units; Cormorant 4/7, Humble 5/9, Litchfield pre-collapse 8/9 conditional on positive period means. Signs in conditional survivor estimates cannot substitute for full-roster effects. Four-corner Shapley weights and covariance components sum to observed change on retained units.

| Panel | Early/late count coverage (%) | Phi allocation | Phi dynamics | Relative SD allocation | Relative SD dynamics | Phi allocation omit stable |
|---|---:|---:|---:|---:|---:|---|
| Palmer_COR | 85.8/100.0 | -0.3075 | 0.4514 | -0.2359 | 0.3011 | true |
| Palmer_HUM | 82.0/100.0 | 0.0625 | -0.3014 | -0.0014 | 0.0193 | false |
| Palmer_LIT | 99.5/100.0 | 0.1103 | 0.0323 | -0.0157 | 0.2289 | true |
| Signy_ad | 100.0/100.0 | 0.0093 | -0.0162 | -0.0084 | -0.0017 | true |
| Signy_ch | 100.0/100.0 | 0.0623 | -0.1616 | 0.0025 | 0.0731 | true |
| Ross_6 | 100.0/100.0 | 0.0296 | 0.0163 | 0.0005 | 0.0491 | true |
| Ross_3 | 100.0/100.0 | 0.0134 | -0.0140 | 0.0003 | 0.0493 | true |

Signy two species: allocation component of phi positive in every 8/10/12-year comparison and every single-transition omission, also centered-only. Dynamics component negative in all three widths but omission-sensitive. Actual phi change not uniformly positive; both main windows negative, and every main actual phi change is omission-sensitive. Ross allocation phi component positive at six and three unit grains, all omissions and centered-only; actual phi nearly unchanged at 3 grain. Litchfield pre-collapse conditional positive allocation; not a complete five-panel mechanism replication. Palmer conditional allocations mixed and width-sensitive. Thus relative portfolio erosion via allocation remains a support-limited arithmetic pattern, not universal realized decline in stability. Absolute relative SD depends on local fluctuation amplitudes and covariance/mean-scale change. In Ross six-unit main corner, allocation accounts for .000501 of .049620 SD change, dynamics .049120; both components are omission-sensitive. Do not claim a statistically identified dominant causal process.

## Decision and boundary
Previous PR225 fixed the same full-period standardized fluctuation matrix while swapping historical median count weights. Current analysis allows covariance and scale to change across periods and uses mean weights for exact observed aggregation. These are different estimands, not a contradiction or an independent replication. Key finding: concentration can erode relative buffering while observed stability can be offset or exacerbated by changing local variance/covariance and aggregate scale. Two Signy species and one Ross system are full-roster examples, two Ross grains not independent; Palmer survivor conditionals are separate. No demonstrated climate-driven effect, causal selection for stable breeding units, or generalized resilience decline. No additional unit-specific climate data or independent demographic series. Existing papers/main unchanged. Next only a bounded same-window count-noise sensitivity or an independent source with calibrated survey error; do not tune window lengths for significance.
