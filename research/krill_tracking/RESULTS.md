# Palmer 2020 krill and water-column tracking

[Protocol](PROTOCOL.md) · [Source checks](source.py) · [Analysis](analyse.py) · [Full aggregate](summary.json) · [Successful Actions run 50598446535](https://github.com/zuizui0223/mina/actions/runs/50598446535) · [Time-budget protocol](TIME_COST_PROTOCOL.md)

The original 4,007 unique January–February acoustic swarm detections on 12 dates were eligible for matching. Primary analysis retained 2,656 detections at 10–<50 m matched to 713 complete co-located profiles (500 m, 300 s); 2,747 complete profiles were available within the survey bounds and sampled dates. Reference conditions were 1.34466 °C and 33.62851 practical salinity (equal-date representative conditions at 30 m). The nearest match across profiles spanned the full 10–49 m search range. Approximate depth coordinates remain subject to ±1 dbar. Within-date models adjusted for latitude, longitude and hour, weighting dates equally. All 9,999 bootstrap draws were valid for every fit.

Changes in median detected swarm-centre depth (m) per 10 m deeper predictor, with 95% date-bootstrap intervals:

| Analysis | Centres | Profiles | Closest T–S match | Mixed-layer depth |
|---|---:|---:|---:|---:|
| primary | 2656 | 713 | -0.49 [-1.86, 1.14] | -0.65 [-1.58, 0.18] |
| shift_minus1 | 2644 | 699 | -1.19 [-2.53, 0.44] | -0.65 [-1.57, 0.17] |
| shift_plus1 | 2670 | 724 | -0.43 [-1.43, 1.00] | -0.63 [-1.53, 0.19] |
| 250m | 2439 | 674 | -0.44 [-1.71, 1.05] | -0.62 [-1.56, 0.17] |
| all_depths | 3433 | 796 | 0.41 [-1.29, 2.29] | 0.53 [-0.62, 1.41] |

Primary leave-one-date-out slopes ranged from −0.81 to −0.04 m for the T–S match and −0.84 to −0.30 m for mixed-layer depth. All depth-range sensitivities retained intervals spanning zero. The unrestricted outcome changed the sign of both estimates. Between-date median depths were also weakly or negatively correlated with the primary predictors (T–S Spearman −0.42; MLD +0.07, 12 days, descriptive). No evidence of positive tracking of this reference water or of mixed-layer depth. A one-for-one response is far outside the estimated interval under the primary model, but the model covers a short contemporary survey, observed detections and a restricted depth range. The reference is a representative physical water sample, not a validated krill niche. Acoustic effort, absence and tracking of particular swarms are unresolved; future vertical migration, causal effects of warming, and the entire prey distribution are outside scope.

Suggested supplement paragraph: At Palmer Deep Canyon we compared the depths of detected krill swarms with the depth of the closest temperature–salinity match to typical 30 m water at each acoustic sampling location and with local mixed-layer depth. Within sampling dates, a 10 m deeper analogue corresponded to a −0.49 m change in median swarm-centre depth (95% interval −1.86 to +1.14 m; 713 profiles over 12 dates). Mixed-layer depth gave −0.65 m (−1.58 to +0.18 m). Estimates did not become clearly positive under changes in depth coordinates, matching tolerances or outcome depth range. These observations suggest that vertical physical opportunities and prey tracking can be decoupled. Whether Antarctic krill distributions track water properties over longer timescales remains open.

Provenance: first run 50598322720 failed because Pandas cannot handle big-endian numerical arrays; second run 50598372079 attempted to convert all NetCDF variables and failed on character data. Third run used native floats for the five numerical inputs only, retaining the frozen analysis. No effect estimates were reported by failed runs. Manuscript GCB-08r3 unchanged; new result is exploratory.
