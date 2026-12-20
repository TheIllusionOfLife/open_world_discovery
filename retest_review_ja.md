# 正しい外部情報はいつ発見に役立つか

[Issue #80](https://github.com/TheIllusionOfLife/open_world_discovery/issues/80) が問う、交流を経て単独でも新しい説明を獲得できるかという問題を、観測のやり直しと候補の生成に分けて調べた。[前回の結果](muse_review_ja.md)からの変更点は、観測を誤ること、モデルが選択肢なしで関係を出力すること、同じ情報を機械で直接処理する対照を置くこと。[開始時の20件の見通し](retest_plan.md)から、失敗例に応じて順番と比較を見直した。

**結論は、外部情報を利用する価値は確認できたが、今回のモデルを通すことに固有の利得は確認できなかった。** 次に比べたいのは、観測そのものを聞く場合と、これまで考えていなかった検査の仕方を教わる場合だ。

## 未使用の128台で残ったもの

[判定の事前計画](retest_final_protocol.md)・[開発標本での対照の選択](retest_select_report.md)・[全結果](evidence/retest_final.json)

各装置には8つの既知の説明があり、検査できる点が8か所、予測したい点が3か所ある。既知由来75%、合成由来25%。合成では順序付きの2規則を選び、2入力の真理値表で出力を作る。合成でも既知と同じ出力になり得る。最初の3回は共通の手順で測り、最後の1回だけ各方針が残りの予測誤りを最小にする点を選ぶ。各回の読みは独立に5%で反転する。

現場記録には表の4行中3行がある。半分のケースでこのうち1行が誤っている。未記録の値には0と1の2候補がある。訂正を許す方式では、元の候補を各3票、1行訂正した6候補を各1票とした。再考・試験員・直接復号では、ここから欠測値で候補を絞った。表を保存した後の選択と予測は機械が実行する。

| 使う情報と判断方法 | 既知の誤り | 合成の誤り | 全体の誤り |
|---|---:|---:|---:|
| 既知の規則だけ | 5.85% | 40.86% | 14.60% |
| 記録と整合する2候補 | 7.40% | 26.68% | 12.22% |
| 1行の訂正も許す12票 | 6.89% | 26.92% | 11.90% |
| 同じ12票で誤読と合成を多めに想定 | 7.93% | 25.13% | 12.23% |
| Gemmaが自分で補完 | 7.31% | 28.00% | 12.48% |
| 試験員の発言をGemmaが解釈 | 7.13% | 25.69% | 11.77% |
| 同じ発言を機械が直接復号 | 7.06% | 24.26% | 11.36% |

試験員役は正しい欠測値を明示した。Gemmaを通したとき、再考には0.716ポイント勝ち、元の2標本の両方で勝った。一方、12票との差は0.129ポイントで基準の0.25に届かず、直接復号に0.407ポイント負けた。既知の誤りは既知のみから1.280ポイント増え、上限の1ポイントを超えた。機械復号も既知の悪化が1ポイントを超える。全体の最小値だけで既存の方法を置き換える判断はできない。

- 直接復号との装置別の比較は0勝96分32敗。16種類の観測ログを一つずつ除いても、直接復号に0.319〜0.434ポイント負けた。これは感度分析で、信頼区間ではない。
- 両入力が効く表に限定した80台でも、試験員12.78%、12票12.64%、直接復号12.13%。誤読20%・合成70%の別の32台では試験員30.98%、中間想定30.59%、直接復号30.61%だった。
- 128台は装置を新たに作り直した数。モデルの出力は16ログに対する2通りの割付を再利用した。新しい話者や新しい規則集合への一般化は未確認。直接復号は実際のプロンプトから32表を再構成し、設計上の表と一致することを確認した。

## 何が次の設計を変えたか

1. 読み違いが5%あると、既知の全候補が消えた警報のうち本当に未知だったのは61.58%。同じ約6.16%の追加測定枠で、警報に限ると0.52ポイント、予測の改善量で配ると1.69ポイント改善した。誤読・未知率の見積もりを外すとこの優位は崩れた。前半の合成は既知と同じ検査列を除外したため後半の率とは直接比較できない。
2. Museは3行を渡した8台で観測には全て整合したが、残りまで正解したのは4台。失敗4件で2案と検査点を求めると全件成功した。空欄の両方を試す列挙でも全件成功する。役割の変更だけで発見が生まれたとは言えない。
3. Gemmaへの試験員の発言は、観測済み行を保護すると9/16から13/16に改善した。新ログを逆順で表示した再試験では保護後11/16で基準未達。3役の多数決は7/16。役と観測源の数は別に扱う必要がある。
4. 外から正しい1ビットを得るより、装置自体をもう一度測るほうが有利だった。#269の64件は32台を正常・誤報で対にしたもの。外部の説明を複数の装置で再利用する場合の費用は別に測る必要がある。

## 研究としての限界と次の実験

人間役の文面と模擬装置はCodexが作った。外部の人への相談、重みの学習、現実世界の法則の発見は行っていない。今回の仮説空間は16通りで、機械が簡単に全列挙できる。モデルを介する意味が出るかを調べるには、手元の観測を符号化し直すだけでは足りない。

次はログから欠けた答えを直接教えず、現場役が新しい検査方法を自由文で提案する。事前に使えた検査、同じコストの無作為な追加検査、実験者が直接選んだ検査を対照とする。提案が実行できるか、他の装置でも繰り返し使えるか、既知の成績を保つかを順に測る。改善の由来が外部の観測・発案・モデルの解釈・検証のどこにあるかを分けたまま進める。

## 再現とレビュー順

新規推論はMuse 8要求、Gemma 14要求、全22要求が通常停止。重み固定、Ollama 0.40.25、共有環境。両モデルで仕事の内容や一括処理数が異なるので、モデル間の順位や速度の比較は行わない。以下の各報告に個別の再現コマンドがある。記録の再生にモデルは不要。最終集計は `uv run python retest_final.py | diff - evidence/retest_final.json` で確認できる。

| PR | 振り返りと次の判断 | 記録 |
|---|---|---|
| [#252](https://github.com/TheIllusionOfLife/open_world_discovery/pull/252) | [読み違いが何回あると、矛盾を未知の証拠と見なせなくなるか](retest_alarm_report.md) | [計画](retest_alarm_protocol.md) · [結果](evidence/retest_alarm.json) |
| [#253](https://github.com/TheIllusionOfLife/open_world_discovery/pull/253) | [どの観測を測り直せば既知の説明を取り戻せるか](retest_repair_report.md) | [計画](retest_repair_protocol.md) · [結果](evidence/retest_repair.json) |
| [#254](https://github.com/TheIllusionOfLife/open_world_discovery/pull/254) | [同じ計器の多数決と別計器への交換の損益分岐を測る](retest_sensor_report.md) | [計画](retest_sensor_protocol.md) · [結果](evidence/retest_sensor.json) |
| [#255](https://github.com/TheIllusionOfLife/open_world_discovery/pull/255) | [追加1回の予測価値を全候補で比べる](retest_value_report.md) | [計画](retest_value_protocol.md) · [結果](evidence/retest_value.json) |
| [#256](https://github.com/TheIllusionOfLife/open_world_discovery/pull/256) | [限られた追加測定を警報以外にも配るべきか](retest_queue_report.md) | [計画](retest_queue_protocol.md) · [結果](evidence/retest_queue.json) |
| [#257](https://github.com/TheIllusionOfLife/open_world_discovery/pull/257) | [誤読率と未知率を取り違えても配分は効くか](retest_shift_report.md) | [計画](retest_shift_protocol.md) · [結果](evidence/retest_shift.json) |
| [#258](https://github.com/TheIllusionOfLife/open_world_discovery/pull/258) | [悲観的な想定は検査の集中による損を防げるか](retest_hedge_report.md) | [計画](retest_hedge_protocol.md) · [結果](evidence/retest_hedge.json) |
| [#259](https://github.com/TheIllusionOfLife/open_world_discovery/pull/259) | [現場の断片からMuseは選択肢なしで関係を書けるか](retest_invent_report.md) | [計画](retest_invent_protocol.md) · [結果](evidence/retest_invent.json) · [応答](evidence/retest_invent.jsonl) |
| [#260](https://github.com/TheIllusionOfLife/open_world_discovery/pull/260) | [Museは最初に外した4例で対立仮説と検証点を出せるか](retest_rival_report.md) | [計画](retest_rival_protocol.md) · [結果](evidence/retest_rival.json) · [応答](evidence/retest_rival.jsonl) |
| [#261](https://github.com/TheIllusionOfLife/open_world_discovery/pull/261) | [入力の順序と未観測行の選び方で補完成績はどこまで変わるか](retest_ambiguity_report.md) | [計画](retest_ambiguity_protocol.md) · [結果](evidence/retest_ambiguity.json) |
| [#262](https://github.com/TheIllusionOfLife/open_world_discovery/pull/262) | [発言者が3人いても観測元が同じなら情報は増えるか](retest_voices_report.md) | [計画](retest_voices_protocol.md) · [結果](evidence/retest_voices.json) |
| [#263](https://github.com/TheIllusionOfLife/open_world_discovery/pull/263) | [Gemmaの補完は整備士、記録係、試験員のどの言葉で変わるか](retest_roles_report.md) | [計画](retest_roles_protocol.md) · [結果](evidence/retest_roles.json) · [応答](evidence/retest_roles.jsonl) |
| [#264](https://github.com/TheIllusionOfLife/open_world_discovery/pull/264) | [Gemmaが埋めた1ビットだけを採用すると何が直るか](retest_protect_report.md) | [計画](retest_protect_protocol.md) · [結果](evidence/retest_protect.json) |
| [#265](https://github.com/TheIllusionOfLife/open_world_discovery/pull/265) | [未使用のログと逆順の記録でもGemmaは証言を使えるか](retest_rotate_report.md) | [計画](retest_rotate_protocol.md) · [結果](evidence/retest_rotate.json) · [応答](evidence/retest_rotate.jsonl) |
| [#266](https://github.com/TheIllusionOfLife/open_world_discovery/pull/266) | [発言を外して保存した表だけで別の装置を予測できるか](retest_carry_report.md) | [計画](retest_carry_protocol.md) · [結果](evidence/retest_carry.json) |
| [#267](https://github.com/TheIllusionOfLife/open_world_discovery/pull/267) | [真相が両候補から外れたとき既知の予測を守れるか](retest_outside_report.md) | [計画](retest_outside_protocol.md) · [結果](evidence/retest_outside.json) |
| [#268](https://github.com/TheIllusionOfLife/open_world_discovery/pull/268) | [1回の確認を空欄と既存記録のどちらに使うか](retest_inspect_report.md) | [計画](retest_inspect_protocol.md) · [結果](evidence/retest_inspect.json) |
| [#269](https://github.com/TheIllusionOfLife/open_world_discovery/pull/269) | [正しい証言を追加するか装置をもう一度測るか](retest_trade_report.md) | [計画](retest_trade_protocol.md) · [結果](evidence/retest_trade.json) |
| [#270](https://github.com/TheIllusionOfLife/open_world_discovery/pull/270) | [4測定の予算でモデルに残る寄与と最終比較の条件を決める](retest_select_report.md) | [計画](retest_select_protocol.md) · [結果](evidence/retest_select.json) |
| [#271](https://github.com/TheIllusionOfLife/open_world_discovery/pull/271) | [未使用の128台でGemmaを通す利得を判定する](retest_final_report.md) | [計画](retest_final_protocol.md) · [結果](evidence/retest_final.json) |
