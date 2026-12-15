# Antarctic ocean climate exposure · v0.23

Author-review draft, 16 December 2026

[Main manuscript PDF](documents/mina_v023_manuscript.pdf) · [Supporting Information PDF](documents/mina_v023_supporting_information.pdf) · [Main text](manuscript/MANUSCRIPT_V0_23_CORE.md) · [Supplementary text](manuscript/SUPPORTING_INFORMATION_V0_23.md) · [Table index](TABLE_INDEX.csv)

## 潜水深度をそろえて排出シナリオを比較する

Signyのペンギン3種の装着記録176件を使った。標本を採った年や繁殖段階によって、アデリー型とヒゲ型の不一致率の順位は入れ替わる。一方、両シナリオで同じ深度上限を使うと、記録がカバーする全範囲（27.2〜100 m）で高排出時の不一致率が高かった。これは13モデルの平均についての結果で、Signyの100 mでは3モデルが増加し、10モデルは同値だった。

下表は2081–2100年の夏、各地点の100 km圏内で過去の約30 m層の水温と塩分が同時に見つからない割合の差。許容幅は年々変動の1標準偏差。SSP5-8.5からSSP2-4.5を差し引いたパーセントポイントで示す。

| 深度の上限 | Signy | Biscoe Point |
|---|---:|---:|
| アデリー型 | ＋23.64 | ＋23.10 |
| ヒゲ型 | ＋16.90 | ＋21.47 |
| ジェンツー型 | ＋5.13 | ＋17.42 |
| 一律100 m | ＋3.35 | ＋17.15 |

Biscoe PointにはSignyの記録を適用した。両地点で同じモデルを使った。シナリオごとに別の深度分布を仮定すると、差が逆転する組み合わせもある。将来の行動、餌の利用や繁殖への影響は未検証。

![Figure S8. High minus moderate emissions at matched depth limits, with the 100 m comparison.](figures/FigureS8.png)

## Evidence and interpretation

- [Figure S7](figures/FigureS7.svg) and [Table S13](replay/signy/tables/TableS13_Signy.csv) show how season, breeding stage and weighting affect the ordering of depth samples. Deployment counts may include repeated individuals.
- [Figure S8](figures/FigureS8.svg) and [Table S14](replay/paired_depth/tables/TableS14.csv) compare the scenarios at fixed depth limits. The 13-model mean increase spans 3.35–49.19 percentage points at Signy and 14.18–33.09 at Biscoe Point. These bounds apply to any common distribution over the tested limits when the same weights apply to both scenarios and all models.
- [Model influence](replay/paired_depth/tables/full_depth_influence.csv) and [changing samples](replay/paired_depth/tables/changing_samples_all.csv) show the limitations. One model contributed 90.6% of the summed change at 100 m at Signy. Assigning 2013 incubation to moderate emissions and 2011 guard to high emissions for chinstrap produced −8.52 and −4.62 points, respectively. The exercise changes search opportunity by construction.

## Reproduction

The two exploratory analyses use derived Signy and CMIP6 inputs in this directory. See the [Signy methods and attribution](replay/signy/README.md), [paired comparisons](replay/paired_depth/README.md) and [CMIP6 data references](citations/CMIP6_DATA_REFERENCES.md). The replay checks 1,872 previous scenario values, 30,784 nonmissing sample scores and 1,360 evaluation points across 32 settings. The climate fields and raw animal records are outside the scope of this replay.

Run in a working copy of this directory with Python 3.12, NumPy 2.3.5, pandas 2.2.3 and Matplotlib 3.10.8. The first command checks the tracked files before the scripts regenerate outputs. To rebuild the two editable Word documents, use the final command with python-docx and Pillow installed.

```sh
sha256sum -c SHA256SUMS
python3 replay/signy/replay.py
python3 replay/signy/check.py
python3 replay/signy/plot.py
python3 replay/paired_depth/score.py
python3 replay/paired_depth/check.py
python3 replay/paired_depth/plot.py
python3 editorial/build_documents.py
```

The table index keeps the full review package paths and adds the location of each available file relative to this directory. Entries marked “author package only” refer to earlier analyses and are unnecessary for the two replays above. For the radius analysis see [v0.21](../synthesis_v21/replay/radius/README.md). [Earlier author-review material](../synthesis_v18/) remains available. Final authorship, permissions for any further source redistribution, code licensing and a permanent deposit remain open.
