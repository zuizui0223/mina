"""Write v0.17 result notes directly from the complete, fixed output grid."""
from pathlib import Path
import json
import pandas as pd

P=Path(__file__).resolve().parent
E=pd.read_csv(P/'bridge_summary.csv')
M=pd.read_csv(P/'bridge_model.csv')
I=pd.read_csv(P/'bridge_influence.csv')
Q=json.loads((P/'SCORING_QA.json').read_text())
A=json.loads((P/'INDEPENDENT_WITNESS_AUDIT.json').read_text())
settings=[('annual_sd',.5,'0.5 SD'),('annual_sd',1.,'1 SD (primary)'),('annual_sd',2.,'2 SD'),('absolute',1.,'Absolute T=0.25 / S=0.1')]

def select(radius,method='annual_sd',scale=1.,weight='model_equal',scenario='ssp585',ref='shallow'):
    return E.loc[(E.radius==radius)&(E.method==method)&(E.scale==scale)&(E.weight==weight)&
                 (E.scenario==scenario)&(E.ref==ref)].iloc[0]

lines=['# Same-reference bridge completed — v0.17',
'', '14 December 2026 (Asia/Tokyo). Frozen post-result design: `1ffc423eda14234a6aee3e2d25992bbcbdf5bd64`.',
'', '## Main result', '',
'Within each tolerance, the identical regional historical T/S reference can have separate shallow matches and a joint deeper match; nonzero bridge mass occurs under all four existing settings. This connection persists at both search radii and after omitting MRI. The selected references need not be identical across tolerances. Its amount is strongly dependent on tolerance, radius and model; it is not a uniform model consensus. The primary title and abstract remain unchanged.',
'', 'Every high-emissions shallow split-to-deeper witness occupies water saltier than the reference layer at the same future horizontal cell. Its temperature can be lower or higher. Thus joint T/S matching, with explicit depth and horizontal support, is the consistent interpretation; uniform cooling at the selected deeper match is not.',
'', '## 1. Complete high-emissions sensitivity grid', '',
'All numbers below are equal-model results for historical shallowest-layer references. Split-to-deeper mass and full-column loss are percentages of **all** historical reference mass. Recovery fraction conditions on split mass. Depths to 100 m are searched. There are 13 models and 38 overlapping regional tiles.', '',
'| Tolerance | Radius (km) | Split-to-deeper (% all refs) | Recovered (% split) | Paired support (% all refs) | No match to 100 m (% all refs) | Models with split / recovered |',
'|---|---:|---:|---:|---:|---:|---:|']
for method,scale,label in settings:
    for radius in [100,1000]:
        z=select(radius,method,scale)
        lines.append(f'| {label} | {radius:,} | {100*z.split_deep_only:.4f} | {100*z.split_recovery_fraction:.4f} | {100*z.paired:.4f} | {100*z.cap100_loss:.4f} | {int(z.split_units_positive)} / {int(z.split_deep_only_units_positive)} |')
lines += ['', 'The strict absolute and half-SD settings have nonzero wide-radius recovery in all 13 models; the primary SD1 has seven informative models and six without split. At 2 SD only two models contribute wide-radius recovery. These are different tolerance-defined sets, not four independent replications. At 1,000 km under moderate emissions and 2 SD, no split occurs: its recovery fraction and witness quantities are undefined, not zero.',
'', 'At 100 km, the high-emissions paired support is only 3.29% at the absolute tolerance and 4.88% at half SD, compared with 20.10% at SD1 and 40.21% at 2 SD. Across tolerances these conditional populations differ. Unconditional split-to-deeper mass decreases from moderate to high emissions at 100 km in three settings and increases at 2 SD. It increases in all four settings at 1,000 km. A general claim that higher emissions increase local split recovery would therefore be false.',
'', '## 2. Model and institution sensitivity', '',
'| Tolerance | Radius (km) | Equal models (% all refs) | Omit MRI (% all refs) | Equal institutions (% all refs) | MRI share of model-equal recovered mass (%) |',
'|---|---:|---:|---:|---:|---:|']
for method,scale,label in settings:
    for radius in [100,1000]:
        z=select(radius,method,scale);o=select(radius,method,scale,'omit_MRI');ins=select(radius,method,scale,'institution_equal')
        ii=I.loc[(I.radius==radius)&(I.ref=='shallow')&(I.scenario=='ssp585')&(I.method==method)&(I.scale==scale)].iloc[0]
        lines.append(f'| {label} | {radius:,} | {100*z.split_deep_only:.4f} | {100*o.split_deep_only:.4f} | {100*ins.split_deep_only:.4f} | {100*ii.mri_share:.2f} |')
lines += ['', 'At SD1 and 1,000 km, MRI supplies 50.72% of recovered mass: the all-model mean is 15.15%, compared with 8.09% after its omission. The bridge survives that omission, but its size remains model-sensitive. At 2 SD, CMCC-CM2-SR5 supplies 85.43% of wide-radius recovery; MRI is not the only possible influential model. The complete influence and all leave-one-out ranges are retained in `bridge_influence.csv`.',
'', '## 3. The actual matching cell: what changes with depth?', '',
'The selection rule is fixed: first deeper native layer with a joint match, then minimum standardized Chebyshev distance within that layer, then lowest native index on ties. The following means condition on split-to-deeper historical reference mass after equal month/tile/model aggregation. They are not means of model-level conditional means.', '',
'| High emissions, primary SD1 | 100 km | 1,000 km |',
'|---|---:|---:|']
z100=select(100);z1000=select(1000)
for label,col in [
    ('First matching native depth (m)','witness_depth_conditional'),
    ('Depth below historical reference layer (m)','witness_depth_offset_conditional'),
    ('Reference-layer T residual (degrees C)','witness_ref_residual_T_conditional'),
    ('Deeper-minus-reference T (degrees C)','witness_g_T_conditional'),
    ('Deeper-layer T residual (degrees C)','witness_deep_residual_T_conditional'),
    ('Reference-layer S residual (archived units)','witness_ref_residual_S_conditional'),
    ('Deeper-minus-reference S (archived units)','witness_g_S_conditional'),
    ('Deeper-layer S residual (archived units)','witness_deep_residual_S_conditional')]:
    lines.append(f'| {label} | {z100[col]:.6f} | {z1000[col]:.6f} |')
for label,col in [('Cooler and saltier (% selected references)','witness_g_Tneg_Spos_conditional'),
                  ('Warmer and saltier (% selected references)','witness_g_Tpos_Spos_conditional'),
                  ('Too cold and too fresh at reference layer (% selected references)','witness_ref_Tneg_Sneg_conditional')]:
    lines.append(f'| {label} | {100*z100[col]:.4f} | {100*z1000[col]:.4f} |')
lines += ['', 'For each saved event, reference-layer residual + deeper-minus-reference difference = deeper-layer residual, independently for T and S. The deeper residual is within the chosen componentwise tolerance; it need not be zero. These differences describe vertical structure in one future scenario/month at the same horizontal cell. They do not measure historical-to-future cooling or salinification, nor movement of a water parcel.',
'', 'All high-emissions shallow witnesses are saltier at the deeper level in all four tolerances and all three ensemble weightings. Temperature is less consistent: at primary SD1, 75.92% of selected wide-radius reference mass cools and 24.08% warms with depth. At 2 SD the wide-radius conditional mean deeper-minus-reference temperature is +0.291 degrees C; at primary SD1 after omitting MRI it is +0.033 degrees C. At primary SD1, 8.66% of wide-radius selected references start too cold and too fresh at the selected cell, so warming with depth can help their temperature match. Neither uniform cooling nor a universal temperature-versus-salinity dominance claim follows.',
'', 'The earlier v0.16 adjacent-layer hydrography uses near-30-m references and immediate neighboring levels. Its nearly universal cooler/saltier lower layer is a different diagnostic from the first deeper match for shallow references here. The two results should not be substituted for one another.',
'', '## 4. Near-30-m bridge retained', '',
'All near-30-m outputs are included rather than restricting reporting to shallow successes. At high emissions and 1,000 km, deeper-only split mass is 19.39%, 3.03%, 0.033% and 23.52% at half SD, SD1, 2 SD and absolute tolerance; the SD1 additionally has 1.59% of all references with recovery in both directions. At 100 km, half-SD and absolute settings retain some shallower-only and bidirectional recovery. These all-level counts are not an equal-opportunity direction test; the original equal-adjacent analysis remains the directional control.',
'', '## 5. Verification and current state', '',
'- 15 original archive pins and their available member manifests verified. The common wet support, reference queries, model roster and original weighting are unchanged.',
'- 15,808 tile rows, 416 model rows and 96 weighted ensemble rows; 31,956 auditable selected-query/month records and 988 support rows.',
'- All 75,088 saved SD1 tile masses replayed; 2,600 model and 200 ensemble values additionally matched. Maximum reported numerical difference is 1.11e-16.',
'- 50,336 direct raw scalar checks, 712,448 direct raw joint checks and 231,648 KD-tree comparisons passed. The aggregator also checks 63,232 tolerance/radius nesting comparisons and 7,904 identical scenario paired-support values.',
f'- Independent audit checked all tile event-weight sums and support rows, and a fixed first/last sample of {A["sampled_witnesses"]:,} witness events against original archives ({A["raw_pair_level_evaluations"]:,} raw candidate-depth comparisons). All {A["strata_count"]} strata were retained, including {A["empty_strata_count"]} with no witness. This is not an exhaustive source replay of every saved witness.',
'', 'This specific analytical goal is complete. Remaining original-source reconstruction, formal author/reuse decisions and durable publication deposit are separate existing tasks. No extra biological-response model, submission or merge was performed.',
'', '## Evidence files', '',
'`bridge_tile.csv.gz`, `bridge_model.csv`, `bridge_summary.csv`, `bridge_scenario_contrast_unit.csv`, `bridge_scenario_contrast_summary.csv`, `bridge_influence.csv`, `TableS11_shallow_complete.csv`, the per-model checkpoint witnesses/support, `SCORING_QA.json`, `aggregation_qa.json`, `INDEPENDENT_WITNESS_AUDIT.json`, and `FigureS5_bridge_complete.png/.svg/.pdf`. All claims above derive from these saved results and the pinned archived model fields.']
(P/'RESULT.md').write_text('\n'.join(lines)+'\n')

j=['# v0.17 — 表層の分離と深層の再出現を、同じ参照で接続',
'', '2026年12月14日', '',
'## 結論と完了した作業', '',
'**浅い層で別々の場所にしか見つからない水温・塩分の組合せが、より深い層では同時に見つかる。この接続は、既定の4許容幅すべてで確認できた。** 元の論文の主題・タイトル・要旨を維持し、同じ過去の参照を追った感度解析と一致セルの説明を加えた。',
'', '1. 13モデル・38地点の既存比較を、0.5 SD、1 SD、2 SD、絶対幅の全条件へ拡張した。',
'2. 深い層で一致した過去の参照について、同じ将来セルの浅層と深層の水温・塩分を直接照合した。',
'3. 補足図S5、表S11、本文v0.17、再現コード・全派生表・検証記録を作成した。',
'', '## どのくらいの参照で接続したか', '',
'高排出・21世紀末。数値は「浅層で水温と塩分が分かれ、深層で同時一致した参照」が、全過去参照に占める割合。海域面積・ペンギン個体数・適地面積の割合ではない。', '',
'| 許容幅 | 100 km | 1,000 km |', '|---|---:|---:|']
for method,scale,label in settings:
    j.append(f'| {label} | {100*select(100,method,scale).split_deep_only:.2f}% | {100*select(1000,method,scale).split_deep_only:.2f}% |')
j += ['', '主解析の1 SDでは、1,000 kmの15.15%は7モデルから生じ、6モデルには浅層の分離自体がなかった。MRIモデルを除いても8.09%が残る。一方、2 SDの1,000 kmでは2モデルだけが寄与し、CMCCが85.43%を担う。接続の存在は残るが、その量をモデル共通の値とは扱わない。',
'', '100 kmの主解析では、分離した参照の70.35%が深層で回復したが、全参照の36.13%は100 mまで探しても一致しない。狭い範囲での無条件の分離回復量は、4条件中3条件で高排出の方が少ない。高排出ほど局所の回復が増える、という結論にはしない。',
'', '## 同じセルで何が補われたか', '',
'高排出で浅層の分離から深層一致へつながった参照では、4許容幅すべてで、一致先の深層は同じセルの浅層より塩分が高かった。水温の上下は一様ではない。主解析・1,000 kmでは75.92%が低温化、24.08%が高温化を伴って一致した。',
'', '主解析の一致先の平均深度は100 kmで28.48 m、1,000 kmで19.40 m。いずれも回復した参照の重みで求めた、最初に一致するネイティブ層の深度であり、ペンギンの移動・潜水深度を推定した値ではない。',
'', '主張は、水温と塩分の**同時一致が深さ方向で再び成立する**ことに置く。水温が必ず低下するという説明は採らない。元の約30 m基準・隣接層の解析と、今回の最浅層基準・最初の一致深度は、参照と選ぶ深度が異なる。',
'', '## 検証と残る範囲', '',
'全15,808設定行と31,956一致イベントを保存。旧主解析の75,088数値を再現し、独立実装で固定412イベントの元データ・深度選択・一致セル・重みを照合した。',
'', '今回の接続解析は完了。27モデルの全南極表層解析と、13モデルの地域深度解析は異なる支持範囲を持つ。将来の利用可能な餌、移動経路、繁殖・個体群応答はこの比較から推定していない。投稿・マージは行っていない。',
'', '詳細な数値・分母・反対方向の結果は `RESULT.md`、全条件は `bridge_summary.csv`、変更箇所は本文v0.17を参照。']
(P/'SUPERVISOR_BRIEF_JA.md').write_text('\n'.join(j)+'\n')
print('Wrote RESULT.md and SUPERVISOR_BRIEF_JA.md')
