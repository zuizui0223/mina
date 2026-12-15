# Antarctic ocean analogues | v0.21 author review

[Main text](manuscript/MANUSCRIPT_V0_21_CORE.md) · [Supporting information](manuscript/SUPPORTING_INFORMATION_V0_21.md) · [Review response](REVIEW.md) · [Table S12](replay/radius/ensemble.csv) · [Model contrasts](replay/radius/contrasts.csv)

## 同じ13モデルでの排出シナリオ比較

[モデル別の結果と解釈](PAIRED_SCENARIOS.md) · [全16設定](replay/radius/paired_summary.csv) · [計算コード](replay/radius/paired.py)

候補格子数を統一した主設定で、1,000 kmと100 kmの差はSSP2-4.5の3.09ポイントからSSP5-8.5の18.38ポイントへ広がった。差の拡大は9/13モデル。高排出で広域の値が局所を上回った13/13モデルとは比較が異なる。補足資料SR8に追記した。

## 査読対応

高排出・年別1 SD・最大深度100 m。Palmer周辺38タイルで、各モデル・地点の100 km圏と同数の水平格子を各範囲から抽出した期待値。分母を全歴史参照に固定すると、浅層で水温と塩分が別々に一致し、深層で初めて同時に一致する割合は100 kmの1.38%から1,000 kmの19.76%へ増加した（13/13モデル）。500 kmでは22.63%で、距離とともに一律には増えない。深さを加えた回復総量は5モデルで増え、8モデルで減った。実際の移動・潜水行動や適応度への効果は未検証。

![Figure S6](figures/FigureS6.svg)

## Reproduction

The regional comparison is exploratory. See [the calculation notes](replay/radius/README.md) for the v0.19 input archive, equations and checks. The archive is required separately. From replay/radius run run.py with its absolute path, then aggregate.py, check.py, review.py and plot.py. The first two commands regenerate the tile checkpoint and model/ensemble CSVs. Without the archive, plot.py uses the included tables. Review.py additionally needs the regenerated tile file. The original surface model table is included for the distance check. Python 3.12, numpy, scipy, pandas, pyproj and matplotlib were used.

This Git snapshot contains the revised texts, Figure S6, the new scripts and derived summaries. TABLE_INDEX.csv describes the full author package. The large tile checkpoint, legacy artwork, Word and PDF are separate. Earlier source receipts remain under [synthesis_v18](../synthesis_v18/). The document builder requires the full figure set. No submission or public licence has been issued.
