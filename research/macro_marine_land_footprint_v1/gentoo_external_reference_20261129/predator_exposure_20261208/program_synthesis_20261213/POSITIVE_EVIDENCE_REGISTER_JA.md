# mina 肯定成果統合台帳 — 2026-12-13

## 位置づけ

現行GCB候補v0.14の科学的数値を変更しない。旧66件台帳の判定、現PR231の主要結果記録と関連の実行済みPR・11月末の沿岸機会研究を再整理した。以下は57の成果・限定的な肯定的観察の項目であり、独立した57検定でも、全ブランチの完全なファイル監査でもない。古い台帳のC1 2件・C2 20件を末尾に原判定のまま収録する。最新の数値に置換された旧閾値・旧モデル成果は歴史的発展として区別し、同じデータの再解析・数値再現・支持ゲート・先行文献の知見を独立した発見に数えない。著者未承認、投稿・マージなし。

**共通の研究問題：** 気候と繁殖集団の変化を、総量だけでなく空間配置の変化として捉える。海洋の環境条件の配置と繁殖個体の配置の双方が、環境への曝露を変えうる。ただし気候の再配置が実際の採餌・繁殖集団の再配置を起こす因果連鎖は未実証。

## A. 海洋気候・地理的機会（物理的成果）

| ID | 成果 | 実際の証拠 | 限界・判定 | 論文化の位置 | 出典 |
|---|---|---|---|---|---|
| A01 | 海氷以外の海況軸 | 1525沿岸区画、同一104月。SIC–SST r=−0.853、SIC–SSS −0.031、SST–SSS +0.041。相関PCAのPC1 61.88%とPC2 33.23%（塩分）。 | 環境軸の記述。観測・再解析の空間推定量は異なる。生物ニッチの独立性ではない。 | 初期物理背景 | [DECISION_V28_COMMON_PERIOD.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/DECISION_V28_COMMON_PERIOD.md)（blob 9c7ee4350bda） |
| A02 | 冬季ポリニヤの非冗長性 | 1525区画の共通39月。SIC・SSS・SSTで説明するP100のR²=.004512、同一ブロック内R²=.111075。 | 線形記述であり独立した因果機構ではない。 | ポリニヤ研究の背景 | [DECISION_V29B_COMMON_POLYNYA.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/DECISION_V29B_COMMON_POLYNYA.md)（blob 063bd83e9a92） |
| A03 | 歴史的な海氷機会の変化 | 1719区画、1991–2000→2011–2020の平均SIC 67.09→65.07%、1179区画で減少。SIC<20%に対応する固定露岩ヒット画素2.67→4.18%。 | 固定地理の海況。新しく露出した陸地や実際の入植ではない。 | 背景 | [DECISION_V28_COMMON_PERIOD.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/DECISION_V28_COMMON_PERIOD.md)（blob 9c7ee4350bda） |
| A04 | 初期3モデルの複合環境変化 | 1401沿岸区画。高排出末期の平均SIC −27.05pp、SSS −0.306、SST +1.036°C。3モデルすべてでSIC減少かつ淡水化となる固定地図露岩面積62.83%。 | 3モデル・Aug–Nov・観測基準へのデルタ加算。DJFの27モデル結果と別の推定量。 | 先行探索。現GCBの独立再現にはしない | [DECISION_V31C_FUTURE.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/DECISION_V31C_FUTURE.md)（blob 018fa0ffba2d） |
| A05 | ジェンツー参照の多変量類似条件縮小 | 3モデルの地図露岩面積。南極＋近年外部44座標の3変数類似面積40.60→0.96–6.65%。SIC単独40.84→58.09–70.14%。 | 別々の閾値・地理背景・季節。外部地域の参照移転は弱い。種の生息適地予測ではない。 | 旧稿の限定結果 | [README.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/README.md)（blob d7f5f5c7a932） |
| A06 | 初期3モデルの組合せ新規性 | 過去の3変数の個別範囲内でも共同条件が新規になる条件付き割合が過去基準より12/12シナリオ・時期・モデルで上昇。 | 変化する条件付き集合。後の同一参照27モデル検定とは別。普遍的なSST最大説は不成立。 | 現GCBへの方法発展 | [JOINT_NOVELTY_DECISION.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/diagnostics/JOINT_NOVELTY_DECISION.md)（blob 88cc76754fac） |
| A07 | 27モデルの多変量条件消失 | 1346区画、年々変動SD1、1000km。中→高排出末期の同時適合条件消失10.50→30.44%（27/27増）、個別条件は残るが同時適合なし6.70→16.19%（23/27増）。後者が増加量の47.6%。 | 閾値依存。単に変数を追加したことによる構造的な大小関係と、シナリオ差を区別。SICが最弱指標という当初仮説は撤回。 | GCB Fig1 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/axis_calibration/RESULT.md) |
| A08 | 分離増加の統計的内訳 | joint-only増加9.494pp中、少なくとも一対が不一致の増加9.393pp。非排他的T–Sフラグ+8.206pp。周辺分布+7.793pp、順位配置+1.701ppの対称分解。 | 重複フラグは加算不可。合成場は物理的介入でない。共分散機構を実証していない。 | GCB Fig2 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/noncoincidence_mechanism/RESULT.md) |
| A09 | 同一参照の水平分離 | 両シナリオでT/Sの個別条件が残る87.23%の参照質量。分離2.92→15.77%、最短集合間距離3.11→23.78km、27/27モデル。108繁殖記録区画では1.86→12.44%・1.15→17.52km。 | 実際の水塊・動物移動ではない。繁殖区画だけの特異的曝露ではない。 | GCB主結果 Fig2 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/thermohaline_geometry/RESULT.md)、[結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/synthesis_v10/audit/TableS5_paired_surface_cohorts.csv) |
| A10 | 水平探索域の重要性 | 旧絶対閾値の100→500kmで共同条件消失がADPE 17.28、CHPE 28.54、GEPE 29.70、ユキドリ11.70、ナンキョクフルマカモメ10.77pp低下。 | 探索域を広げると消失が減るのは構造的。量は記述的。共通地域で種差が逆転するため遊泳・飛翔能力の効果ではない。 | 範囲感度・旧稿 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/radius_reference_sensitivity/RESULT.md) |
| A11 | 鉛直探索による物理的回復 | 13モデル・38区画、100km、約30m参照、SD1高排出。固定深度消失71.17→100mまで29.53%。回復した質量の99.93%が深い側のみ。全13モデルに回復、11モデルに残余消失。 | 候補増加の効果を含む。実際の生物学的救済、全南極への外挿ではない。 | GCB Fig4 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/STAGE2_RESULT.md) |
| A12 | 等しい隣接層での方向性 | 38区画で高排出・100kmの深い側のみ11.14%、浅い側のみ0.03%、11正・2同値。Biscoe/Signyで8.65/13.81%対0%、各8正・5同値・0逆。 | 同じ13 GCM。中排出にも偏りがあり、高排出ほど偏りが強いとは言えない。近似等距離と厳密等距離6モデルを区別。 | GCB主要鉛直証拠 Fig4/5 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/LOCAL_DIRECTION_13_RESULT.md)、[結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/STAGE2_RESULT.md) |
| A13 | 同一浅層参照の水平分離から深層回復 | 13モデル・38区画。高排出1000kmで15.1466%の全参照が浅層分離から深い層の同時適合へ。7/13モデルで非ゼロ、MRI寄与50.72%、除外8.09%。100kmでは1.38%、全層消失36.13%。 | 最浅層なので深い側のみが可能。事後診断、SD1のみ。要旨の中心から外したまま。 | GCB FigS3 接続 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/synthesis_v11/reviewer_bridge/RESULT.md) |
| A14 | 海氷の空間集約による差の過小表示 | 93の支持された繁殖地ペアすべてで、共有しない元海氷画素の差が元100km平均より大きい（中央値7.834 vs 3.491pp、比3.032）。 | 集約・測定結果。独立した93の気候実験でも生物の利用域でもない。 | 測定論の背景 | [PR #215](https://github.com/zuizui0223/mina/pull/215) |

## B. 実際の海域利用・潜水・資源（生物との接点）

| ID | 成果 | 実際の証拠 | 限界・判定 | 論文化の位置 | 出典 |
|---|---|---|---|---|---|
| B01 | 実際に利用した地点でも水平分離 | BAS/RAATD 190追跡・24953測位点、NPDC 78羽・15438点。11/11集計パネルで分離率・距離増加。 | 同じモデル場。利用域の超過は5/11・7/11のみ。実際の将来行動、個体の害は測定していない。 | GCB Fig3/S2 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/thermohaline_tracks/source_recovery/REPLAY_RESULT.md) |
| B02 | 追跡地点の3変数不一致 | ペンギン10パネルのうちSignyの8パネルでは高排出joint loss 12.17–17.32%、joint-only 7.86–13.61%、SIC-only 0。Hukuro/Pointe Géologie joint 39.91/38.91%。Petrel joint49.83%、joint-only11.16%。 | パネルの定義・追跡方式は異なる。利用域対周囲の一貫した超過なし。B01と同一入力の別指標。 | GCB FigS2 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/tracking_replication/RESULT.md)、[結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/axis_calibration/RESULT.md)、[結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/synthesis_v14/MANUSCRIPT_V0_14_CORE.md) |
| B03 | 実測Signy潜水深度と物理的探索可能性 | 47/118/11装着記録の補正深度q95中央値53.61/65.30/92.78m。Signy同一気候参照の高排出消失27.98/19.95/5.60%、Biscoe46.34/41.58/32.08%。 | 深度上限拡大は構造的に候補を増やす。繁殖段階でヒゲとアデリーの順序が変わる。生理的限界・種の脆弱性ではない。 | GCB Fig5 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/LOCAL_DIRECTION_13_RESULT.md) |
| B04 | 観測した餌群深度の表層との差 | 3559音響群、1036プロファイル、15日。群深度−5–10mはT −0.497°C、S +0.254、15日とも冷・高塩。いずれか閾値外80.72%。 | 同一調査、深度軸の原出力未確認。餌の選好や温暖化への応答ではない。 | v0.11保管・v0.14外 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/acoustic_depth_bridge/RESULT.md) |
| B05 | 保持プロファイルの深度表現 | 3448群、1024プロファイル。浅層表現で共同条件消失74.05%、同じ候補プロファイルの群深度2.64%、15/15日で改善。 | 観測に基づく表現精度の診断。実際の餌密度・捕食者応答の検証でない。B04と同じ調査。 | v0.11保管 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/acoustic_depth_bridge/LOCAL_ANALOGUE_AND_DIVE_RESULT.md) |
| B06 | 観測位置・深度を参照にした気候診断 | 13モデル、2864群、3元水平セル。高排出100km固定深度/50m/100m消失77.27/49.27/35.80%。 | モデル上の過去気候を観測位置・深度で参照。実測餌の将来分布ではない。3セルで独立地域再現なし。 | v0.11保管 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/SWARM_REFERENCE_13_RESULT.md) |
| B07 | Palmerタグの深度条件付き診断 | 29 ADPE/16 GEPEタグ。共通参照・高排出100kmで77.67/37.10%消失。観測位置参照・自己上限65.86/42.42%、共通100m上限38.69/39.59%。 | 同一参照と異なる参照を区別。タグ権利未確定で現稿から除外。種の生理・適応性の差とは言えない。 | v0.11保管 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/PENGUIN_DEPTH_ENVELOPE_RESULT.md) |
| B08 | 冬季ポリニヤと翌夏の同位体指標 | 85地点、439コロニー季。P100が10pp大きいと光学δ15N proxy −1.00‰（−1.68〜−0.33）、塩分調整後−0.92‰。 | 原予測と逆向きの探索的関連。先行冬対後続冬差は不確か、Mertz自然事象・将来予測は支持せず。食性転換ではない。 | ポリニヤ論文 | [PR #214](https://github.com/zuizui0223/mina/pull/214)、[PR #216](https://github.com/zuizui0223/mina/pull/216) |
| B09 | Signy海氷と食性分離 | 9共通季、422胃内容標本。海氷とGEPE−ADPE魚割合差 r=.781。実現した季節海氷による条件付きhindcast MAE .321→.184。 | 9年が環境単位。将来の海氷を知った条件付き予測であり起点時点の予測ではない。 | 歴史的食性・予測論文 | [PR #206](https://github.com/zuizui0223/mina/pull/206) |
| B10 | Crozierでの開水面配置と採餌型潜水 | 24羽・109往復。5日ペア・3季、遠い日−近い日の海上24h当たり採餌型潜水−1.93h。季除外予測MAE2.92→2.22h。 | 3季両側符号反転p=.25、日ペア定義に敏感。後年3.53→3.49h、Petrel島で改善なし。一般係数でない。 | 実行動論文 | [PR #221](https://github.com/zuizui0223/mina/pull/221) |
| B11 | 行動の時空間段階は一致しない | Signy A43 18往復の主潜水域中心の巣からの中央値5.38km。測位可能な最初の反復潜水群12往復中8が域外で開始、域外発14往復の初進入約4h43m。 | 実際の捕食成功・目標場所・氷効果を示さない。主潜水域は行動を事後定義。 | 実行動論文 | [PR #221](https://github.com/zuizui0223/mina/pull/221) |
| B12 | LTER色素と水温・塩分の共同類似 | 歴史的Chl aで片方のみ近い対の資源差増分+0.1625/+0.0825 log1p差。 | 色素は生産速度でない。観測対の重複。現在期の支持不足。LTER権利未確定。 | 補助的・保管 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/observed_resource_bridge/RESULT.md) |
| B13 | 一次生産の限定的関連・深度依存 | 全PPのTのみ近い対+0.1072、Sのみ−0.0733。PP/Chl共通支持ではPPの関連不安定。オキアミ比較の深度表現を変えると分類51.48%が変わる。 | 一般的な二変数資源類似性は不成立。歴史的オキアミ密度・体積の主要対比はむしろ逆。正しい船上PP DOI未確定。 | 補助的・保管 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/primary_production_bridge/RESULT.md)、[結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_resource_bridge/RESULT.md) |
| B14 | ポリニヤ後の光学観測可能範囲 | 冬季P100+10ppに対して翌夏クロロフィル取得カバレッジ+10.38pp（ブロックJK +6.79〜13.97）。 | 濃度の主要仮説は不成立。観測過程の関連であり、生産・餌増加とは呼ばない。 | 測定過程 | [DECISION_V36.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/productivity/DECISION_V36.md)（blob bcd864bc0457） |

## C. 繁殖集団の構造・再編・個体観測

| ID | 成果 | 実際の証拠 | 限界・判定 | 論文化の位置 | 出典 |
|---|---|---|---|---|---|
| C01 | 地域の長期的な共通減少 | Palmer 5島の長期減少PC1 96.4%。年次同期は中程度、島ごとの末路は異なる。 | 地域共通因子の存在の記述。原因の海氷・積雪効果は未同定。 | 地域背景 | [PR #168](https://github.com/zuizui0223/mina/pull/168) |
| C02 | Palmerの繁殖空間収縮 | Cormorant/Humble/Litchfieldの実効繁殖単位数が約19/51/83%減。比例的間引きおよび所定のカウント誤差帰無を超える。 | 発見データ。旧台帳C2。 | 繁殖再編研究 | [PR #168](https://github.com/zuizui0223/mina/pull/168) |
| C03 | Signyアデリーの独立再現 | 事前固定した繁殖単位の集中検定が支持され、比例間引き・固定誤差帰無を超える。 | 旧台帳C1。Palmerとは別地域。Signy厳密期間再計算を別再現には数えない。 | 最強の生態学的再現 | [PR #168](https://github.com/zuizui0223/mina/pull/168) |
| C04 | Signyヒゲの別種再現 | 事前固定した別種の集中検定が支持される。 | 旧台帳C1。同一島の別種であり独立地域も増えたとは数えない。 | 最強の生態学的再現 | [PR #168](https://github.com/zuizui0223/mina/pull/168) |
| C05 | 集中の経路は地域で異なる | Palmerは初期優占単位の交代、Signyは中心単位の維持。全5軌跡の記述κは正（共通値約.25）。 | 普遍的なκ・閾値・不可逆なratchetは不成立。 | 繁殖再編研究 | [PR #168](https://github.com/zuizui0223/mina/pull/168) |
| C06 | Rossの回復量と配置の回復の乖離 | 1999–2001に54.3%減少、次回96.97%回復。逆経路一致90.59%でも6単位の構成回復2.4%（3コロニー28.3%）。 | 一つの観察自然事象。全6単位は占有継続、個体移動や再入植の測定ではない。 | Ecology PR189 | [PR #189](https://github.com/zuizui0223/mina/pull/189) |
| C07 | 繁殖集団の再配置は減少時だけでない | 英国JNCC 1321パネル、604ネットワーク、17種。共通10種の二時期間ΔUは減少+.08845、安定+.06069、増加+.08349。固定帰無範囲を超える。 | 同一JNCC系統。減少−増加の差は不確か。観測誤差モデルは仮定。 | 比較繁殖再編研究 | [PR #220](https://github.com/zuizui0223/mina/pull/220) |
| C08 | 優占繁殖地の交代 | JNCC減少846支持パネル中412（48.70%）で優占地交代。両時期多項帰無15.95%。集中＋交代33.57%対5.96%。 | 同一JNCC原データ、行政的観測単位。実際の捕食者効果・個体分散は不成立。 | C07の関連別指標 | [PR #201](https://github.com/zuizui0223/mina/pull/201) |
| C09 | 全体増加と局所消失の共存 | JNCC増加310パネル中256で局所減少、140で当初正の単位が後期に記録ゼロ。 | 観測ゼロを真の局所絶滅と呼ばない。C07と同じ系統。 | C07の補完 | [PR #220](https://github.com/zuizui0223/mina/pull/220) |
| C10 | 繁殖構成の時間尺度 | 6局所パネルで同じ開始年・終了年の比較でも10年−1年の再配置量の中央値差が正。 | 選択された軌跡・重複窓。一般的な時間依存メカニズムではない。 | 記述感度 | [PR #220](https://github.com/zuizui0223/mina/pull/220) |
| C11 | 異なる繁殖地での個体観測 | Rossひな時標識個体で506羽の出生地外再観察、64羽で出生地外の厳密な活動巣記録、3羽で異なる季に2繁殖地の活動巣。 | 実観測として重要。検出率・観察努力は不均一。64/506を移住・繁殖確率としない。既存原著と同系統。 | 個体過程の観測 | [PR #212](https://github.com/zuizui0223/mina/pull/212) |
| C12 | 同所での種構成の変化 | 6共通繁殖地・67同年カウントでADPE減少/GEPE増加、比の中央値6.02倍。2種小計5/6増、3種小計は4/5増。 | 同年の記録数。競争・置換による個体移動は未同定。 | 歴史的群集再編 | [PR #206](https://github.com/zuizui0223/mina/pull/206) |
| C13 | 局所の繁殖性能と構成 | PalmerでN_effの条件付き関連は循環シフト・機械的結合・誤差感度に耐える。繁殖性能と再配分に2–3年の短い遅れ。 | N_effのheld-out利得は帰無と整合（p=.262）、Signy遅れ2年再現不成立（p=.279）。4–5年加入、win-stay/lose-switchも不成立。 | 機構候補・主結論にはしない | [PR #168](https://github.com/zuizui0223/mina/pull/168) |
| C14 | 形態の地域差と種組成 | 見かけの島別の群集形態差は主に種の組成。種内ADPE差は弱く、年を越えた移転が弱い。 | 探索的な群集・個体形態の区別。固定的な島型の進化を実証していない。 | 別層の境界 | [PR #168](https://github.com/zuizui0223/mina/pull/168) |
| C15 | 植生・アザラシとの同時期の再編 | Signy共通夏のオットセイ−52.8%、ΔH−.0394、ヒゲ−27.8%、ΔH+.0120。逆の集中方向が各夏除外で残る。 | Adélieのrosterで方向が不安定。競争・植生への因果作用を測っていない。 | 別系統の限定比較 | [PR #219](https://github.com/zuizui0223/mina/pull/219) |

## D. 気候場と繁殖数配分を直接接続する成果

| ID | 成果 | 実際の証拠 | 限界・判定 | 論文化の位置 | 出典 |
|---|---|---|---|---|---|
| D01 | 繁殖数配分による固定海氷曝露の狭まり | 24サイト・4重複rosterで早期/近年の巣数中央値を同一SIC場に適用。重み付き空間SD 5.8–44.7%減、各地域除外で負。 | 固定場の算術対比。個体が実際に遭遇した海況でも適応でもない。 | 統合の中心的接続 | [PR #222](https://github.com/zuizui0223/mina/pull/222)、[PR #229](https://github.com/zuizui0223/mina/pull/229) |
| D02 | 空間距離・実効サイト数・曝露分散は異なる | 4rosterの重み付き地理距離は減少。長期17サイトの実効サイト数6.83→7.21でもSIC分散21.18→12.58pp。 | 地理的距離と環境差は一致しない。固定場比較、独立4実験でない。 | D01の機構的説明 | [PR #229](https://github.com/zuizui0223/mina/pull/229) |
| D03 | 将来気候でも配分によって曝露分散が変わる | 3モデル固定SIC異常の比較45/48で分散減、モデル平均16/16減。ただし全地域除外に耐えるのは5/16。27-GCM none300の長期17・短期9も平均SD減。 | 条件反復・roster重複。平均気候消失の減少とは限らない。 | 統合候補 | [PR #223](https://github.com/zuizui0223/mina/pull/223) |
| D04 | 同じ27モデル多変量曝露の配分比較 | 58地点、6親roster。絶対閾値・高排出末期・1000km。ADPE長期17/23: SD17.977→13.897pp、短期9/15:15.055→14.612。CHPE長期12:8.893→9.898、短期18:14.146→14.417。GEPE長期10:16.326→16.954、短期23:16.916→17.156。 | ADPEの全親roster平均差の境界は0を含む。固定同一場、旧閾値。共通サイト種差は不支持。現GCBのSD1・T/S分離と同じ推定量ではない。 | 最も直接的な既存ブリッジ | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/historical_allocation/RESULT.md) |
| D05 | 海氷だけでは配分の効果を表せない場合 | CHPE長期の分散変化SIC+.34pp²対共同気候+30.13pp²、24正3同値。 | 旧絶対閾値の分散分解。地域感度・指標飽和。選択された最強の完全roster。 | D04の指標比較 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/synthesis_v02/REVIEW_AND_RESULT.md) |
| D06 | シナリオ変化と配分効果の大きさ | 完全CHPE/GEPE 4パネルで近年配分を固定した高−中排出の共同消失+18.78〜22.25pp、同じ高排出場の配分変更による平均差の絶対値≤.397pp。 | 異なる反実仮想の記述比較。因果的な重要度や一般的な影響率ではない。 | D04の補完 | [結果記録](https://github.com/zuizui0223/mina/blob/e4d357a08f70a5d5ea8a743f4386decd22b279e2/research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/historical_allocation/RESULT.md) |
| D07 | 時間的な相殺と空間分散の違い | 28年SICの共分散を固定して近年配分に替えるとAdélie4rosterでphi上昇、相対相殺低下。絶対SDは長期17でむしろ低下。 | phiは相対変動指標。個体数の安定性や因果作用ではない。 | 曝露ポートフォリオ研究 | [PR #224](https://github.com/zuizui0223/mina/pull/224)、[PR #228](https://github.com/zuizui0223/mina/pull/228) |
| D08 | 種別の配分効果の対照 | 58サイト6親rosterで固定SIC SDはADPE長/短−44.72/−13.81%、CHPE+10.11/+7.53%、GEPE+6.47/+5.54%。 | 同じ場所にそろう3種比較は支持不足。種固有の応答とみなさない。 | 配分研究 | [PR #230](https://github.com/zuizui0223/mina/pull/230) |
| D09 | 繁殖数時系列の相対相殺と実変動 | Palmer/Signyの5減少パネルの後期配分で相対相殺が弱まる。実際の非重複時期を比較すると4比較可能パネルで絶対SD低下（8/10/12年窓）。 | 配分固定と実現した時期別共分散は別。カウント誤差の補正で潜在的生物分散は同定できない。 | 繁殖ポートフォリオ研究 | [PR #225](https://github.com/zuizui0223/mina/pull/225)、[PR #226](https://github.com/zuizui0223/mina/pull/226)、[PR #227](https://github.com/zuizui0223/mina/pull/227) |

## E. 陸上環境・島の地理（限定的な肯定結果）

| ID | 成果 | 実際の証拠 | 限界・判定 | 論文化の位置 | 出典 |
|---|---|---|---|---|---|
| E01 | 固定植生地図と繁殖地の重複 | 1722機会区画の植生・露岩共検出54.36%、114現代繁殖区画88.60%、同一ブロック期待81.11%。 | 地図化された共検出であり植生の発達、栄養負荷、生物の効果ではない。 | 陸上背景 | [DECISION_V25D.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/DECISION_V25D.md)（blob 618801c805de） |
| E02 | 繁殖数の再配分と固定植生近接度 | 50サイト種の早/近年配分で1km地図面積重み付き近接度ADPE−26.68%、CHPE+17.56%、GEPE+12.10%。厳密出典条件で方向不安定。一方CHPE年次7/7群で正。 | V23同出典・同観測方法で一般種差不成立。年次7群は2地域で重複。植生変化ではない。 | 限定的な地図上配分 | [DECISION_V22.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/DECISION_V22.md)（blob 9be0aa5ecb52）、[DECISION_V23.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/DECISION_V23.md)（blob fa77bb841300） |
| E03 | ポリニヤと記録繁殖地の地理 | 地形をマッチしたCHPE59/6ブロックでP100差+.202pp、GEPE35/6で+.635pp。GEPEの残差＋0.1765、LOBO正。 | 存在―背景の比較で観測努力・種の地理を完全調整していない。占有や選好確率ではない。 | ポリニヤ・地理 | [DECISION_V30C_TERRAIN.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/DECISION_V30C_TERRAIN.md)（blob a738b1bd801d） |
| E04 | 地形調整で植物近接差が弱まる | 同じGEPE焦点集合で共検出差+16.86→+7.95pp。 | 記述的減衰、因果媒介ではない。厳密マッチ・標高感度で頑健でない。 | 地理的交絡診断 | [DECISION_V30C_TERRAIN.md](https://github.com/zuizui0223/mina/blob/analysis/polynya-chlorophyll-lag-20261129/research/macro_marine_land_footprint_v1/DECISION_V30C_TERRAIN.md)（blob a738b1bd801d） |
| E05 | 島を外した営巣位置分類の限定改善 | 南サンドウィッチ3島で原海岸線距離を加えるBrier改善約.0512（3/3島）。 | 独立30mセル支持ゲート不成立。飛翔性・捕食圧・歩行アクセス機構は未同定。 | 別の島嶼研究 | [PR #199](https://github.com/zuizui0223/mina/pull/199) |

## F. 一本化する場合の推定対象と論文構成

統合候補は「気候と繁殖分布の二つの空間再配置が物理的曝露を変える」。地点 i の固定された歴史的参照に対するシナリオ別類似条件消失率 L_i(c)、繁殖数中央値から得た正規化された記録配分 w_i(t) を分け、E(c,t)=Σ_i w_i(t)L_i(c) と定義する。環境場を固定した配分対比と、配分を固定した気候対比は異なるが同じ指標で記述できる。重み付き空間分散も別の応答量として比較する。配分は将来の行動・個体数の予測ではなく実測の過去対比。深度分布はさらに探索候補集合を制限するが、潜水深度による利用可能性と生理的耐性を同一視しない。

- Fig1: 27モデルの環境条件消失と分離、同一参照T/S集合（A07–A09）。
- Fig2: 追跡位置での物理的分離、利用域と周囲の比較（B01–B02）。
- Fig3: 水平と鉛直の接続、近距離残余、同じ隣接層の方向検定（A11–A13）。
- Fig4: Signyの実測深度分布を利用した同一局所参照の探索条件（B03）。
- Fig5候補: 同じ物理場に早/近年の繁殖数配分を適用する接続（D04–D06）。既存の解析は絶対閾値・3変数共同消失。現GCBの年々変動SD1でのT/S分離指標と直接同一ではない。このためD04をそのまま第五図として付けるのではなく、保存済みFig1/2のSD1区画別出力と固定繁殖rosterの共通支持を事前固定し、同じ指標への重み付けが再現できるかを一度だけ確認する。既存PR223/228–230の数値と成果の帰属・重複を先に決める。

この構成が成立すれば「環境条件の配置」「観測された空間利用」「繁殖集団の配分」を一つの曝露会計でつなげられる。ただし独立した人口動態のC01–C11、ポリニヤ／食物網のB08–B14、島嶼地理のE群をすべて本文に並べる必要はない。それらは統合研究の背景・関連論文の証拠として扱う。すでに独立再現されたC03/C04を気候の物理的結果の生物学的な検証に転用しない。旧素材を一括再投稿せず、著者と各成果の帰属を決定する。現行v0.14は保存したまま、統合候補は別扱いとする。

## G. 必ず保存する否定・支持不足の境界

- 気候場の指標順位：SICが一律に最弱という仮説は不成立。種固有の水平範囲効果、利用域の普遍的超過、行動型ごとの曝露差も不成立。
- 鉛直：深度を広げる効果の一部は構造的。高排出ほど方向性増大は示されない。13モデルは全南極代表ではなく、MRIの寄与が大きい。餌と潜水の共位置ゲートは0。Palmer/LTERの利用条件・一次生産出典は保留。
- 繁殖：外部繁殖成功・将来個体数の頑健な予測は不成立。PR206の起点予測や条件付き将来海氷利用も不変予測を超えない。PR168の海氷・積雪×陸上環境、性能遅れの地域外再現、普遍的保護効果は不成立。
- ポリニヤ：観測同位体関連はあるがMertz事象で予測方向の生物応答がなく、因果媒介・食性比・一般的生産増加を主張しない。
- 陸上環境・島：個体数減少による植生増加、捕食圧・飛翔性・島境界の一般効果は未確立。データアクセスや支持の失敗を生物学的なゼロとしない。

## H. 元の肯定判定を保存（旧台帳C1/C2）

次は当時の判定原文（独立再現2行、探索的20行）。本台帳C群と重複する。追加の独立研究数に加えない。出典：[旧66件全表](https://github.com/zuizui0223/mina/blob/ee0155d689a62c62c548220fb52e7463f2c2a544/docs/ENDPOINT_EVIDENCE_LEDGER_FULL_TABLE_V1.md)。

# Full 66-row endpoint evidence table v1

**Frozen main:** `7764523c5f1e536b86084de8583cdd6262ee8fa7`

This is the human-readable rendering of `docs/ENDPOINT_EVIDENCE_LEDGER_V1.csv`. Rows are grouped by evidence tier. Receipts in the same `evidence family` must not be counted as independent replications.

## C1 (2)

| Result receipt | Layer | Provenance | Weight | Final verdict | Evidence family |
|---|---|---|---|---|---|
| `SIGNY_BREEDING_PATCH_CONCENTRATION_RESULT_V1` | replication | prospectively frozen after Palmer discovery | primary_confirmatory | Independent Signy Adelie system replicates concentration beyond proportional thinning under all frozen error models | Signy Adelie confirmation |
| `SIGNY_CHINSTRAP_BREEDING_PATCH_CONCENTRATION_RESULT_V1` | replication | prospectively frozen cross-species test | primary_confirmatory | Signy chinstrap independently replicates concentration direction and null rejection across species | Signy chinstrap confirmation |

## C2 (20)

| Result receipt | Layer | Provenance | Weight | Final verdict | Evidence family |
|---|---|---|---|---|---|
| `CONCENTRATION_DOMINANCE_DESCRIPTIVE_SUMMARY_V1` | local_configuration | post-hoc descriptive | secondary | Same concentration endpoint arises by opposite routes: Palmer dominance turnover, Signy core retention | concentration mechanism boundary |
| `CONTRACTION_SCALING_LAW_SYNTHESIS_V1` | local_configuration | bounded post-hoc closed | secondary | All five local trajectories have positive kappa; common descriptive kappa≈0.25; no common acceleration threshold; ratchet criterion fails | contraction-scaling-posthoc |
| `CONTRACTION_SCALING_RULES_EXPLORATION_SUMMARY_V1` | local_configuration | bounded post-hoc summary | context | Scaling direction is stable descriptively, but first-difference coupling is weak and predictors of kappa fail | contraction-scaling-posthoc |
| `EXPLORATORY_RESULT_V1` | species_phenotype | exploratory | context | Assemblage island morphology is largely species composition; within-Adelie island phenotype is weak and non-transferable across years | phenotype-reassembly |
| `PALMER_BREEDING_PATCH_CONCENTRATION_RESULT_V1` | local_configuration | discovery; post-hoc extension frozen before execution | primary_discovery | Palmer COR/HUM/LIT lose effective breeding components beyond proportional thinning and Poisson/CV10/CV20 count-error nulls | local concentration discovery |
| `PALMER_COLONY_NETWORK_EROSION_RESULT_V1` | mechanism | frozen analysis; later reinterpreted | secondary | N_eff has positive conditional next-year association, but its tiny held-out gain is later shown permutation-compatible | N_eff conditional association |
| `PALMER_EXTERNAL_SPATIAL_TRIANGULATION_RESULT_V1` | local_configuration | external triangulation | secondary | Independent Torgersen mapping confirms strong non-random subcolony-footprint attrition; no code-to-polygon causal crosswalk | spatial triangulation |
| `PALMER_HIERARCHICAL_VARIABILITY_RESULT_V1` | local_configuration | post-hoc hierarchy description | context | Observed temporal compensation is concentrated below island level; later count-error null limits robustness | hierarchical variability |
| `PALMER_HIERARCHY_COMPONENT_COUNT_AUDIT_RESULT_V1` | local_configuration | post-hoc robustness | context | Within-island normalized excess beta exceeds among-island beta after component-count normalization | hierarchical variability |
| `PALMER_LTER_FIVE_ISLAND_SYNCHRONY_RESULT_V1` | regional | frozen descriptive synthesis | primary_context | Five islands share a same-sign long-term decline (PC1 96.4%) but only moderate annual synchrony; island fates diverge | regional direction |
| `PALMER_NEFF_CIRCULAR_COUPLING_RESULT_V1` | mechanism | frozen structured-null robustness | secondary | N_eff coefficient remains unusual under serial-structure-preserving coupled count-error nulls; prediction remains unsupported | N_eff conditional association |
| `PALMER_NEFF_CIRCULAR_SHIFT_RESULT_V1` | mechanism | frozen structured-null robustness | secondary | Conditional N_eff coefficient survives island-wise and joint circular-shift nulls; held-out prediction still fails | N_eff conditional association |
| `PALMER_NEFF_DEMOGRAPHIC_MOMENTUM_RESULT_V1` | mechanism | frozen robustness | secondary | N_eff association persists after one/two lagged growth terms, while incremental predictive gain becomes smaller | N_eff conditional association |
| `PALMER_NEFF_MECHANICAL_COUPLING_RESULT_V1` | mechanism | frozen count-error diagnostic | secondary | Shared census denominator/error cannot generate observed-scale positive N_eff coefficient under frozen error sensitivities | N_eff conditional association |
| `PALMER_NETWORK_STAGE2_RESULT_V1` | regional | bounded local-network extension | context | Local endpoints are heterogeneous: Litchfield extinction, persistence elsewhere, Biscoe Adelie→gentoo replacement; six-island community reassembly not estimable | local endpoint heterogeneity |
| `PALMER_PERFORMANCE_MEMORY_RESULT_V1` | mechanism | exploratory/secondary | secondary | Relative reproductive performance shows weak 1–2 year memory and a bridge to later redistribution, but mechanism remains unidentified | performance-memory |
| `PALMER_PERFORMANCE_REDISTRIBUTION_LAGS_RESULT_V2` | mechanism | post-exposure provenance repair; bounded | secondary | Performance predicts redistribution through lag 2–3; delayed 4–5 year recruitment echo is strongly unsupported | performance-redistribution |
| `PALMER_PHENOTYPE_REASSEMBLY_RESULT_V1` | species_phenotype | post-outcome exploratory extension | secondary | Species sorting dominates assemblage phenotype; within-Adelie island morphology is weak and temporally reassembled | phenotype-reassembly |
| `PAPER2_OBSERVATION_TIMING_SENSITIVITY_RESULT_V1` | static_place | post-primary frozen sensitivity | context | Exact-date and ≤14-day calibration leave negative interaction direction essentially unchanged; no new inferential p-values | Paper 2 robustness |
| `SIGNY_CONCENTRATION_REPLICATION_RESULT_V2` | replication | earlier frozen strict-epoch replication/robustness | secondary | Strict 1998–2009 Signy Adelie roster also supports concentration; same dataset, so not an independent extra replicate | Signy Adelie confirmation |


