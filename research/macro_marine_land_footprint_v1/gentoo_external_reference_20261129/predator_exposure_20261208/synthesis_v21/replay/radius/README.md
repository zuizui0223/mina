# v0.19 | Horizontal extent and depth recovery
2026-12-15. Exploratory follow-up to v0.18, prompted by known endpoint results. Original manuscript unchanged.

## 査読への回答方針

Palmer周辺38タイル、13モデル。参照は最浅層、各地点から2–100 km。将来の同月で浅層の水温と塩分が同時に一致せず、深さを加えて初めて一致する参照を「回復」とした。回復の内訳は、浅層で少なくとも一方の対応条件がない場合と、両方が別々の場所にある場合。海氷は含めない。

SSP5-8.5、年別1 SD、100 mまで。全格子で、回復全体に占める後者は100/300/500/1000 kmで3.02/54.93/78.14/99.61%。全参照に占める後者は1.38/21.18/23.70/15.15%。回復量そのものと内訳を区別する。水平格子数をそろえると後者の構成比は3.02/37.27/46.77/47.62%。50 mでも3.25/35.66/46.04/49.10%。100 mでモデルを一つずつ除くと1000 kmの構成比は45.02–50.45%。全モデルで過半数とは言えない。中排出の同数対照は21.51/56.29/49.79/39.18%で単調増加しない。半径ごとに回復する対象が変わるため、同一の回復事例が別の型に移行したとは言えない。

## Proposed Results paragraph

Under SSP5-8.5, the fraction of depth recoveries preceded by separate shallow temperature and salinity matches rose from 3.02% within 100 km to 54.93%, 78.14% and 99.61% within 300, 500 and 1,000 km, respectively (annual SD1, search to 100 m). The corresponding fractions of all historical references were 1.38%, 21.18%, 23.70% and 15.15%. When each domain was subsampled to the number of unique horizontal cells available within 100 km, the shares of recovery were 3.02%, 37.27%, 46.77% and 47.62%. All 12 models with defined shares at both endpoints showed an increase under this control. The remaining model had no local recovery. Thus the composition of recovery varied with spatial extent even at equal candidate counts, although near-exclusive recovery after separation depended on the full wide-domain search.

## Suggested reply to the reviewer

We agree that recovery after shallow separation and recovery after absence of a scalar match must be distinguished. We now report both components against all historical references and compare their shares of recovery. At 100 km, absence of at least one shallow match preceded most recoveries. At 1,000 km the contribution of prior separation depended strongly on candidate count. We therefore restrict the conclusion to a change in the composition of physical matches across domains. Uniform thinning changes spatial coverage and autocorrelation and does not simulate animal movement. The analysis does not constrain the number of wet vertical levels, prey availability or realized access.

## Figure and method

radius.png shows SSP5-8.5, annual SD1, 2081–2100 against 1995–2014, shallow to 100 m. Panel A stacks recovered portions of all references according to shallow status. Panel B shows the analogous count-matched decomposition. Panel C divides the separated component by total recovery. Points at 100 km coincide. Lines connect tested radii only.

Each model and tile retains its historical DJF reference distribution. Sample k distinct native horizontal cells uniformly without replacement from N in each domain, where k is the corresponding 100-km count. Median N across model–tile combinations was 8, 92, 280 and 1172. Keep each selected column intact. For a set X of shallow matching cells and D of matching cells at any eligible depth through the cap, let R(X) = [choose(N−|X|,k) − choose(N−|X∪D|,k)] / choose(N,k). This is the probability of avoiding X but hitting D. With T and S denoting shallow matches, recovery is R(T∩S). The separated part is R(T∩S) − R(T) − R(S) + R(T∪S). Expectations use the same sample across levels. Average masses with original centre multiplicities, equal months, tiles and models, then divide. The ratio of expectations differs from averaging sample ratios. Undefined shares are blank. No test of significance or causal attribution.

## Reproduction

Use Python 3.12 with numpy, pandas, scipy, pyproj and matplotlib. Run in a disposable copy. Supply the original mina_v011_climate_replay_inputs.zip separately. run.py checks the archive digest and the 15 component archives using the original v0.17 loader in score_bridge_complete.py.

    python run.py /absolute/path/to/mina_v011_climate_replay_inputs.zip
    python aggregate.py
    python check.py
    python plot.py

prior.csv contains v0.18 shallow model endpoints from replay/bridge_complete/bridge_model.csv. 208 rows × 4 quantities matched within 3.34e-16. check.py compared the probability formula with exhaustive subset enumeration for 2,750 synthetic configurations. tile.csv.gz contains 63,232 rows. models.csv and ensemble.csv contain fractions. omit=none retains all models. full uses all cells, equal uses analytical subsampling. fixed and loss are shallow and post-search loss. split and absent are recovered masses from the two shallow classes. share is split/recovery. n and k are horizontal counts. Exploratory review files only.
