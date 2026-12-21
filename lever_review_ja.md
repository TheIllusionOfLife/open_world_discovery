# 経験談から検査方法を作り、別の装置でも使えるか

[Issue #80](https://github.com/TheIllusionOfLife/open_world_discovery/issues/80) が問うのは、交流を終えた後に自分で実験を選んで予測を改善できるか。[前回](retest_review_ja.md)は外部の人間役が正しい欠測値を伝えた。今回は値を教えず、故障調査や保守で気づいた性質を伝えた。[初期の20件の見通し](lever_plan.md)をもとに、前件の失敗ごとに次の比較を決めた。

**現場の経験談をGemmaに解釈させて残す方法には、追試だけを使う方法への上積みを確認できなかった。** 正しい検査原理が分かれば、必要な追試を減らしながら予測も改善する。経験の読み取り、検査表の作成、検査の実行は、それぞれ別の段階で失敗した。

## 最終比較

[比較方法の選択](lever_decision_report.md) · [最終計画](lever_final_protocol.md) · [全結果](evidence/lever_final.json)

装置の左右にそれぞれ3本の入力がある。切替器が指す側の3入力で警報が決まる。2回の通信で、まず切替器を読み、次に有効な側で計算した1ビットを受け取る。警報の決まり方は、2本の一致・不一致を調べる6種と、3本の向きを変えて多数決を取る8種。候補と実行器は実験者が設計した。

最初にプログラムが過去の正しい観測3行で候補を絞る。最終評価でGemmaに見せるのは役の発言と原理の選択肢だけ。残った候補を使い、追試するか、どの入力で試すか、どの表を保存するかをプログラムで決める。追試は10%で誤り、費用は誤予測1件分。32件に再利用する。通常の予測では入力ごとに独立に5%の誤読があり、2本目以降に各2ポイントを課した。以下の損失は予測誤りとこの二つの費用の和に100を掛けた値。小さい方がよい。

| 判断方法 | 追試率 | 全体損失 | 変化系列 | 定足数系列 |
|---|---:|---:|---:|---:|
| 助言なし | 85.71% | 17.57 | 17.75 | 17.44 |
| 開発で選んだ信頼度50% | 85.71% | 17.57 | 17.75 | 17.44 |
| 別の現場の発言を再生、50% | 85.71% | 17.57 | 17.75 | 17.44 |
| Gemmaの解釈を80%信頼 | 85.71% | 17.57 | 17.75 | 17.44 |
| Gemmaの解釈を全面採用 | 37.40% | 23.29 | 29.43 | 18.69 |
| 別の現場の発言を全面採用 | 37.40% | 24.96 | 31.41 | 20.11 |
| 正しい原理を実験者から提供 | 37.40% | 14.07 | 13.61 | 14.41 |

- **主判定は未達。** 開発で50・65・80%が同点となり、事前の規則で50%を採用した。50%では助言が判断を変えないため、主比較は構造上同点。正しい現場と別の現場に情報量の差がないとは言えない。80%でも追試を優先した。全面採用などの参考結果は主判定に使わない。
- 3行の選び方は全56通り。開発に使った1通りを除く55通りで全14規則を調べた。770条件のうち110は一意、288は同じ系列に2説、372は異なる系列に2説が残る。原理が分かると直接選別できるのは最後の372条件だけ。
- 6役それぞれに両系列の新しい言い回しを用意し、記号の割当を交換した24要求で13正解。両方で正しい発言は4/12。評価に使った装置の重み、3行の組、発言文は新しい。原理の種類と6つの性質は以前と共通。770条件は770回の独立した対話ではない。

## 何が効いたかを分ける

### 1. 検査順の効果と本人の実行

正しい読み方を与えると、最初の結果で次の検査を変えれば全問正解できた。事前に検査順を決めた場合の最良でも、誤りは変化系列22.44%、定足数系列22.63%。この差は課題の設計による。

正しい手順をGemma 4 26Bに明示しても、記号と順序の全条件で2手とも実行できた装置は0/8。1台ずつに分けた再試験でも0/8。以降はモデルが提案した検査法を共通プログラムで実行した。自律的な実験選択の改善は主張しない。

### 2. 話の内容と検査表の作成

- 3行に整合する表は全256通りから32通り残る。役の発言で正しい検査表を自由に生成できたのは0/12。空白の違いを許しても1/12。肩書だけ変えると8/12で回答が変わった。
- 原理を明示した説明を2択にすると記号を替えても12/12で正解した。同じ2文の反復であり、正しい配線を6択・8択から選ぶと5/12。原理を選んだ後の機械の復元が重要だった。
- 経験談から原理を選ぶと両記号での正解は開発5/12。2説を区別する追試を渡すとGemmaの改訂は初手7/12から5/12、機械の選別は12/12。問いの提示形式も変わるため、反証に反応できないと一般化はできない。

### 3. 再利用と追試の費用

旧規則を正しく保存できても、設置先で仕組みが変わると誤りが増えた。維持60%、対への交代20%、その他20%では、追試なしが最良なのは17件まで、18〜83件利用で最適な1点の確認、84〜256件で同じ点の3回多数決が最良だった。維持90%では256件まで保存が最良。これは旧規則に基づく設計を固定した場合の損益で、一般の推論コストを測っていない。

### 4. 保存済み実測データ

[CPU性能・自転車利用の出典、処理、ライセンス](probe_field_report.md)。既存の実測データで入力を二値化し、3本から1ビットを送る制約だけを移した。合成課題の分岐の再現ではない。CPUの損失はキャッシュ単独9.77、設計者役の指定を直接使うと16.21、Gemma経由で空白を許すと16.21、訓練最良3入力28.12だった。自転車の一期間は高需要が123日中122日で、常に高需要と答えるだけでも全期間の平均誤り16.76%。正負を等重みにしても役の発言をモデルが仲介する利得は確認できなかった。過去の評価結果を見て作った助言であり、実測での独立検証は残っている。

## 次に何を調べるか

次の候補は、発言から**実行可能な検査を一つだけ提案**させる方法。入力のどの組を変えると2説が分かれるかを本人が決め、観測を受けた後に自分で採否を決める。最初に提示順・記号・複数項目の対応付けを不要にした1件ずつの校正を行う。ここで改善しなければ、外部相談の拡大は見送る。校正を通過した場合だけ、機械が選んだ同額の追試と、以前の別の役への回答を再生する対照を置く。

## 全20件と再現方法

Gemma 4 26B、Ollama 0.40.25、思考出力なし、温度0。人間役はCodexが作成した。推論は合計223要求で、通常停止221、生成上限2（#281の配線選択）。生成上限の2件は失敗として集計した。重み更新や別モデル比較、実在の人との対話は行っていない。

各報告には再現コマンド、当初の判断基準、結果、限界、次の判断がある。再計算はローカルモデルを起動せずに実行できる。最終比較は `uv run python lever_final.py evidence/lever_final.jsonl | diff - evidence/lever_final.json` で確認できる。

| PR | 研究と振り返り | 記録 |
|---|---|---|
| [#272](https://github.com/TheIllusionOfLife/open_world_discovery/pull/272) | [測定結果で次の検査を変える必要が本当にあるか](lever_branch_report.md) | [計画](lever_branch_protocol.md) · [結果](evidence/lever_branch.json) |
| [#273](https://github.com/TheIllusionOfLife/open_world_discovery/pull/273) | [1ビットの送信方法を設計する価値はどこにあるか](lever_space_report.md) | [計画](lever_space_protocol.md) · [結果](evidence/lever_space.json) |
| [#274](https://github.com/TheIllusionOfLife/open_world_discovery/pull/274) | [入力の読み取りにいくら払えると検査の設計に意味があるか](lever_tariff_report.md) | [計画](lever_tariff_protocol.md) · [結果](evidence/lever_tariff.json) |
| [#275](https://github.com/TheIllusionOfLife/open_world_discovery/pull/275) | [どの程度の実験記録なら助言の役割が残るか](lever_library_report.md) | [計画](lever_library_protocol.md) · [結果](evidence/lever_library.json) |
| [#276](https://github.com/TheIllusionOfLife/open_world_discovery/pull/276) | [正しい手順をGemmaは記号と表示順が変わっても実行できるか](lever_execute_report.md) | [計画](lever_execute_protocol.md) · [結果](evidence/lever_execute.json) · [応答](evidence/lever_execute.jsonl) |
| [#277](https://github.com/TheIllusionOfLife/open_world_discovery/pull/277) | [8台分をまとめると何を失うか](lever_single_report.md) | [計画](lever_single_protocol.md) · [結果](evidence/lever_single.json) · [応答](evidence/lever_single.jsonl) |
| [#278](https://github.com/TheIllusionOfLife/open_world_discovery/pull/278) | [同じ3つの観測に対して異なる検査法を必要とする対を作れるか](lever_twins_report.md) | [計画](lever_twins_protocol.md) · [結果](evidence/lever_twins.json) |
| [#279](https://github.com/TheIllusionOfLife/open_world_discovery/pull/279) | [答えを教えない現場の証言でGemmaの設計は改善するか](lever_advice_report.md) | [計画](lever_advice_protocol.md) · [結果](evidence/lever_advice.json) · [応答](evidence/lever_advice.jsonl) |
| [#280](https://github.com/TheIllusionOfLife/open_world_discovery/pull/280) | [担当者の肩書と検査の説明のどちらで出力が変わるか](lever_factor_report.md) | [計画](lever_factor_protocol.md) · [結果](evidence/lever_factor.json) · [応答](evidence/lever_factor.jsonl) |
| [#281](https://github.com/TheIllusionOfLife/open_world_discovery/pull/281) | [説明の種類を見分けられれば、配線まで復元できるか](lever_compiler_report.md) | [計画](lever_compiler_protocol.md) · [結果](evidence/lever_compiler.json) · [応答](evidence/lever_compiler.jsonl) |
| [#282](https://github.com/TheIllusionOfLife/open_world_discovery/pull/282) | [原理を言わずに経験だけ伝えてもGemmaは種類を選べるか](lever_stories_report.md) | [計画](lever_stories_protocol.md) · [結果](evidence/lever_stories.json) · [応答](evidence/lever_stories.jsonl) |
| [#283](https://github.com/TheIllusionOfLife/open_world_discovery/pull/283) | [現場の経験を読み違えても、区別できる追試を使って改訂できるか](lever_revision_report.md) | [計画](lever_revision_protocol.md) · [結果](evidence/lever_revision.json) · [応答](evidence/lever_revision.jsonl) |
| [#284](https://github.com/TheIllusionOfLife/open_world_discovery/pull/284) | [保存した検査表は装置が替わっても役に立つか](lever_reuse_report.md) | [計画](lever_reuse_protocol.md) · [結果](evidence/lever_reuse.json) |
| [#285](https://github.com/TheIllusionOfLife/open_world_discovery/pull/285) | [古い記録を再利用するとき追試をどこで行うべきか](lever_verify_report.md) | [計画](lever_verify_protocol.md) · [結果](evidence/lever_verify.json) |
| [#286](https://github.com/TheIllusionOfLife/open_world_discovery/pull/286) | [実測装置で3つの入力をまとめると1つの入力より役立つか](lever_field_report.md) | [計画](lever_field_protocol.md) · [結果](evidence/lever_field.json) |
| [#287](https://github.com/TheIllusionOfLife/open_world_discovery/pull/287) | [実測データで担当者の提案をGemmaに解釈させる価値はあるか](lever_adviser_report.md) | [計画](lever_adviser_protocol.md) · [結果](evidence/lever_adviser.json) · [応答](evidence/lever_adviser.jsonl) |
| [#288](https://github.com/TheIllusionOfLife/open_world_discovery/pull/288) | [実測で見えた差は回答の形式や偏った評価群に依存するか](lever_robust_report.md) | [計画](lever_robust_protocol.md) · [結果](evidence/lever_robust.json) |
| [#289](https://github.com/TheIllusionOfLife/open_world_discovery/pull/289) | [何回使い続ければ追試の費用を回収できるか](lever_payback_report.md) | [計画](lever_payback_protocol.md) · [結果](evidence/lever_payback.json) |
| [#290](https://github.com/TheIllusionOfLife/open_world_discovery/pull/290) | [現場の発言をどの程度信じ、追試でいつ覆すか](lever_decision_report.md) | [計画](lever_decision_protocol.md) · [結果](evidence/lever_decision.json) |
| [#291](https://github.com/TheIllusionOfLife/open_world_discovery/pull/291) | [未使用の55通りで、現場の経験と追試の寄与を分ける](lever_final_report.md) | [計画](lever_final_protocol.md) · [結果](evidence/lever_final.json) · [応答](evidence/lever_final.jsonl) |
