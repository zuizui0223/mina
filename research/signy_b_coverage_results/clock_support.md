# Signy B | Clock sensitivity and bootstrap feasibility, 20 December 2026

**None of the 39 distinct clock scenarios met the frozen 9,500/9,999 full-rank requirement.** This is a design failure for these scenarios. It provides no evidence for or against biological coupling.

[Plan](../signy_behaviour_plan/README.md) · [Source review](../signy_daily/pre_score_review.md) · [Code](../signy_daily/offsets.py) · [Common offsets](https://github.com/zuizui0223/mina/actions/runs/50559585001) · [Full replay](https://github.com/zuizui0223/mina/actions/runs/50559672301) at 23f7216d12994a5489068a6330f891c366d5d770.

We added hours to both GPS and TDR timestamps together, preserving peak-to-fix matches. Positive three hours represents a hypothetical conversion from UTC−03:00 to UTC. No offset is established by these runs. The 25 common hourly shifts and 16 combinations of 0/+3 by season share two scenarios. All common results matched across runs. The 140 daily GDEX subsets cover the union of scenarios. Never combine observations across scenarios.

We rebuilt dates, daily eligibility, consecutive pairs, ocean joins, solar terms, weights and seven-day blocks. The original peak selection and baseline checks were retained. The response was set to zero before forming the daily design. We tested weighted design rank using the frozen solver, PCG64 seed 20261218 and crossed draws. All scenarios met coverage thresholds and had full rank before resampling. Every draw retaining all seasons had full rank. Thus all rank losses were attributable to missing seasons. Missing counts can overlap.

At +3 h, the 2011/12 season still had only four deployments and four blocks. Its omissions declined by 90, but 2013/14 omissions increased by 424. No empirical slope, interval or season-omission slope was computed. The UTC source and release evidence remain unresolved. Do not infer an offset from eligibility. Differential instrument corrections or timestamp drift would require independent documentation and rematching from raw data.

## Aggregate results

Single values apply to all seasons. Slash-separated shifts refer to 2011/12, 2013/14, 2015/16 and 2018/19 in that order. Validity is the number of full-rank draws divided by 9,999.

| Hours added | Pairs | Deployments | Dates | Cells | Blocks | Changes ≥2 m | Missing 2011 | Missing 2013 | Missing 2015 | Missing 2018 | Valid | Validity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| -12 | 382 | 82 | 89 | 61 | 26 | 236 | 455 | 301 | 9 | 1 | 9244 | 92.45% |
| -11 | 375 | 82 | 83 | 61 | 24 | 231 | 814 | 536 | 4 | 1 | 8679 | 86.80% |
| -10 | 390 | 86 | 89 | 59 | 24 | 233 | 816 | 462 | 2 | 2 | 8751 | 87.52% |
| -9 | 399 | 82 | 86 | 63 | 23 | 244 | 814 | 1388 | 4 | 0 | 7887 | 78.88% |
| -8 | 428 | 84 | 88 | 65 | 23 | 262 | 804 | 852 | 4 | 0 | 8384 | 83.85% |
| -7 | 415 | 84 | 84 | 60 | 23 | 254 | 804 | 876 | 2 | 0 | 8361 | 83.62% |
| -6 | 421 | 87 | 86 | 64 | 24 | 263 | 839 | 333 | 4 | 1 | 8851 | 88.52% |
| -5 | 448 | 88 | 88 | 66 | 24 | 281 | 798 | 233 | 4 | 2 | 8979 | 89.80% |
| -4 | 447 | 87 | 86 | 64 | 24 | 279 | 1033 | 251 | 8 | 2 | 8729 | 87.30% |
| -3 | 432 | 88 | 86 | 59 | 24 | 267 | 1013 | 201 | 4 | 1 | 8802 | 88.03% |
| -2 | 429 | 90 | 87 | 62 | 24 | 268 | 1054 | 167 | 6 | 3 | 8786 | 87.87% |
| -1 | 415 | 91 | 87 | 62 | 24 | 258 | 996 | 190 | 6 | 0 | 8826 | 88.27% |
| 0 | 407 | 90 | 89 | 60 | 24 | 253 | 1054 | 191 | 1 | 3 | 8770 | 87.71% |
| 1 | 392 | 86 | 85 | 59 | 24 | 239 | 816 | 254 | 4 | 2 | 8936 | 89.37% |
| 2 | 385 | 87 | 88 | 58 | 24 | 227 | 839 | 242 | 2 | 2 | 8932 | 89.33% |
| 3 | 380 | 83 | 79 | 57 | 22 | 226 | 964 | 615 | 8 | 2 | 8467 | 84.68% |
| 4 | 378 | 83 | 81 | 54 | 21 | 223 | 707 | 885 | 10 | 2 | 8437 | 84.38% |
| 5 | 357 | 81 | 81 | 53 | 23 | 205 | 711 | 947 | 11 | 1 | 8362 | 83.63% |
| 6 | 349 | 75 | 77 | 54 | 21 | 191 | 968 | 1465 | 20 | 1 | 7679 | 76.80% |
| 7 | 351 | 76 | 82 | 54 | 22 | 204 | 918 | 1176 | 9 | 1 | 7986 | 79.87% |
| 8 | 353 | 81 | 85 | 59 | 22 | 209 | 963 | 1130 | 16 | 0 | 7979 | 79.80% |
| 9 | 350 | 79 | 87 | 58 | 24 | 208 | 715 | 547 | 14 | 0 | 8759 | 87.60% |
| 10 | 355 | 78 | 87 | 59 | 23 | 214 | 732 | 538 | 25 | 0 | 8738 | 87.39% |
| 11 | 355 | 82 | 86 | 57 | 25 | 230 | 641 | 516 | 6 | 3 | 8851 | 88.52% |
| 12 | 382 | 82 | 89 | 61 | 26 | 243 | 406 | 338 | 13 | 1 | 9254 | 92.55% |
| 0/0/0/3 | 399 | 87 | 86 | 57 | 24 | 235 | 1033 | 210 | 4 | 3 | 8770 | 87.71% |
| 0/0/3/0 | 395 | 90 | 86 | 61 | 23 | 244 | 1021 | 197 | 11 | 2 | 8788 | 87.89% |
| 0/0/3/3 | 387 | 87 | 83 | 58 | 23 | 226 | 990 | 191 | 11 | 3 | 8816 | 88.17% |
| 0/3/0/0 | 399 | 86 | 85 | 60 | 23 | 252 | 1004 | 672 | 7 | 2 | 8377 | 83.78% |
| 0/3/0/3 | 391 | 83 | 82 | 56 | 23 | 234 | 1002 | 659 | 5 | 2 | 8399 | 84.00% |
| 0/3/3/0 | 387 | 86 | 82 | 61 | 22 | 243 | 979 | 623 | 10 | 5 | 8432 | 84.33% |
| 0/3/3/3 | 379 | 83 | 79 | 57 | 22 | 225 | 964 | 615 | 8 | 2 | 8467 | 84.68% |
| 3/0/0/0 | 408 | 90 | 89 | 60 | 24 | 254 | 1054 | 191 | 1 | 3 | 8770 | 87.71% |
| 3/0/0/3 | 400 | 87 | 86 | 57 | 24 | 236 | 1033 | 210 | 4 | 3 | 8770 | 87.71% |
| 3/0/3/0 | 396 | 90 | 86 | 61 | 23 | 245 | 1021 | 197 | 11 | 2 | 8788 | 87.89% |
| 3/0/3/3 | 388 | 87 | 83 | 58 | 23 | 227 | 990 | 191 | 11 | 3 | 8816 | 88.17% |
| 3/3/0/0 | 400 | 86 | 85 | 60 | 23 | 253 | 1004 | 672 | 7 | 2 | 8377 | 83.78% |
| 3/3/0/3 | 392 | 83 | 82 | 56 | 23 | 235 | 1002 | 659 | 5 | 2 | 8399 | 84.00% |
| 3/3/3/0 | 388 | 86 | 82 | 61 | 22 | 244 | 979 | 623 | 10 | 5 | 8432 | 84.33% |
