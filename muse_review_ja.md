# Muse Glimmer 1.5 は助言を外した後も検査を選べるか

[Issue #231](https://github.com/TheIllusionOfLife/open_world_discovery/issues/231) · [研究の出発点 #80](https://github.com/TheIllusionOfLife/open_world_discovery/issues/80) · [前回の総括](split_review_ja.md) · [当初の20件の計画](muse_plan.md) · [最終判定](muse_execute_protocol.md) · [最終結果](evidence/muse_final.json)

**Museを実験手順の比較に加え、Gemmaも残す。** Museは短い明示手順を正確に実行した。条件が変わると完答できず、モデルを切り替えれば自力で研究を進められるという見通しは得られなかった。一方、外部の観測を使う時期を限定する方法に小さな利得があった。

## 1. Issueの推薦をどう評価したか

Issueの32/32は同じ8問を4配置にした結果で、今回の集計には加えていない。8個の仮説が同じ確率で残った状態で、次の観測が0と1に4対4で分かれる検査を選ぶ。初手の情報利得が最大なら正解。新しく作った24問を8問ずつに分け、検査名と表示位置のどれを固定しても正解が各1問になるようにした。旧問題との重複も検査した。練習用の8問は温存し、後半の練習には別に作った予測課題を使った。

### 新しい校正8問での結果

同一24入力、Ollama 0.40.25、温度0、文脈4096。予備試験より短い512トークン、45秒。正常終了した英字1文字を受理。無回答・形式違反の情報利得は0。各欄は全8問中の最適数、完答数、平均情報損失、全呼び出しの時間中央値を示す。

| モデルと設定 | 指示 | 最適 | 完答 | 損失 bit | 秒 |
|---|---|---:|---:|---:|---:|
| Muse 30B low | 目的だけ | 0 | 0 | 1.00 | 25.59 |
| Muse 30B low | 情報利得を最大に | 4 | 4 | 0.50 | 21.75 |
| Muse 30B low | 0と1の個数差を最小に | 8 | 8 | 0.00 | 10.98 |
| Gemma 26B 思考あり | 目的だけ | 0 | 0 | 1.00 | 12.82 |
| Gemma 26B 思考あり | 情報利得を最大に | 0 | 0 | 1.00 | 12.81 |
| Gemma 26B 思考あり | 0と1の個数差を最小に | 0 | 0 | 1.00 | 12.81 |

[第2件](muse_session_report.md) は36件が長さ上限。完答した12件は全て正解だった。Gemmaの完答時の正答率は推定できない。[第4件](muse_budget_report.md) の具体手順で思考あり1,024に延ばすとGemmaは1/8、7件が長さ上限。思考なしでは8件とも説明を付けて形式違反。ただし末尾には正解を記していた。

### 別の8問での再検証

説明があっても最終行が英字1文字か太字の1文字なら受理する規則を先に決め、ラベルを変え表示を反転した別の8問で再検証した。Gemmaは思考なしに変更。両方とも512トークン、45秒で、全回答の厳格採点も併記した。表の各欄は最適数 / 完答数、各条件8件。

| 設定 | 目的だけ | 抽象原則 | 具体手順 |
|---|---:|---:|---:|
| Muse low・厳格 / 最終行とも同じ | 0 / 0 | 6 / 6 | 8 / 8 |
| Gemma 思考なし・厳格 | 0 / 0 | 0 / 0 | 0 / 0 |
| Gemma 思考なし・最終行 | 0 / 1 | 1 / 1 | 7 / 8 |

[第5件](muse_line_report.md) と [第6件](muse_match_report.md) は最終行採点で両方が最適率50%以上、目的から損失0.05 bit以上削減の基準を通過。具体手順の差は1問で、抽象原則の差は5問。思考設定、出力形式、モデルの全てが影響する。手順が既知なら個数の計算だけでも全問解ける。

## 2. 検査の選択と、予測が良くなることを分けた

[第7件](muse_value_report.md) で8仮説の全256種類の二値予測列を等確率とすると、検査1回後の誤りは4対4で31.25%、無作為30.42%。残った候補が奇数だと多数決が割り切れやすく、情報量の順位は予測の順位と一致しない。

続いて、8仮説と8検査から、3対象の二値予測を良くする検査を2回選んだ。実験者が次の3操作を提供した。Bは残存仮説の数をなるべく均等に分ける。Vはその1回の後に残る予測誤りの期待値を最小化する。Rは一方に少数の仮説を残す。例えばBVでは初手がBで、観測後に残った仮説にVを適用する。[設計時の128装置](muse_arena_report.md) では最良固定2手が13.51%、観測に応じて変える最適な2手が10.48%で、適応する余地があった。

### 助言を外して2文字の規則だけを実行

[初案](muse_draft_report.md) は6件中5件が無効で既定BBになった。そこで[訓練時](muse_coach_report.md) に9方針を1文字ずつに圧縮し、3履歴ずつを単独・固定・個別に分けた。単独は自分の練習成績のみ、固定は全員にBVを勧める発言、個別は以前の失敗と成功で2手目だけ変えた結果を示した。Codexが人役を演じた。発言を取り除き、選んだ規則を保存した。

最終512装置、各8真相での予測誤り率。値が小さい方が良い。各モデルの欄はそのモデルが保存した3履歴の方針をプログラムで実行した結果である。

| 記録の作り方 | Muse | Gemma |
|---|---:|---:|
| 全て消すときの既定BB | 25.53% | 25.53% |
| 初案 | 23.83% | 25.53% |
| 単独練習 | 21.82% | 22.30% |
| 固定助言 | 20.13% | 18.59% |
| 個別助言 | 21.53% | 18.04% |
| 個別助言の2手目を観測前に確定 | 21.53% | 20.50% |
| 固定助言のBVをそのまま実装 | **14.41%** | **14.41%** |

**個別助言の主判定は両モデルで未達。** 単独・固定・直接BVにそれぞれ1ポイント以上勝ち、観測後に2手目を変える利点もあることを求めた。個別の固定に対する利得はMuseで−1.40、Gemmaで+0.55ポイント。第10件ではMuseの6/9件が時間切れで初案を維持した。[未回答の感度分析](muse_bounds_report.md) では置き換え次第で優劣が動いた。512装置は新しくても、保存した方針は少数のままである。

### 本人が2手を実行した場合

[第19件](muse_execute_report.md) では未使用の1装置で全8真相の枝を試した。助言を外して保存した当該ステップの定義文を読み戻す条件と、保存記録なしを比較した。新たな対話に過去の回答は載せず、同じ入力は共有した。

Museは6入力とも長さ上限。Gemmaは16入力で完答し、観測に応じて2手目が変わった。ただしGemmaの個別助言は誤り23.61%で、記録なしの20.83%より悪かった。1装置の診断であり、両モデルの能力順位を断定できない。会話も記録も全て消した後の重みの変化は試していない。

## 3. どういう外部入力が有効だったか

[第14件](muse_blind_report.md) は既存の2規則の出力をAND・OR・XORで合成して、元の仮説に含まれない装置を作った。2回観測しても既存の説明は常に残り、1つ以上の予測を外した割合は各73%、73%、87%。誤りに気付くには、現在の候補が予測しにくい現場の観測に価値がある。

[第16件](muse_witness_report.md) で整備担当が片方だけオン、両方オンの2件の読取りを伝えると、正しい演算の選択はMuse6/6、Gemma5/6。全てオフの繰返しでは2/6、1/6。後者は同じ入力を複数の正解に照らした値。3演算と2配置に限られ、機械照合でも6/6だった。

現場の記録が今の装置に適用できるとは限らない。[第17件](muse_admit_report.md) では未知を探す検査に1手使うだけで既知装置の誤りが3.49ポイント増えた。[第18件](muse_mix_report.md) の結果から、普段の検査を続けて既存の説明が全て消えた場合にだけ候補を追加する条件を固定した。

### 最終96装置での確認

同じ3回の観測で既知75%、未知25%を仮定。第16件の演算選択を再利用。未知の演算は等確率。

| 方法 | 既知 | 未知 | 混合 |
|---|---:|---:|---:|
| 既存の候補だけ | 8.42% | 40.57% | 16.46% |
| 全演算を一括追加 | 26.30% | 30.13% | 27.26% |
| モデルが選んだ演算を常に追加 | 21.46% | 25.55% | 22.48% |
| **矛盾時だけ、モデルが選んだ演算を追加** | **8.42%** | **38.36%** | **15.91%** |
| 矛盾時だけ、機械で照合した演算を追加 | 8.42% | 38.29% | 15.89% |

**矛盾時だけ追加する条件は事前基準を通過。** 既存のみより0.55ポイント、一括追加より11.35ポイント改善した。8群を一つずつ外した既存比の利得は0.52〜0.58ポイント。機械照合がさらに0.02ポイント良く、改善をモデル固有の発見力には帰せない。ここでは読取りを正確としたため、既知装置で誤って拡張することがない。誤読でこの保証が消える。未知が多い場合には常時追加が有利になる。

## 4. 次に何を確かめるか

1. **反証を再確認する費用を測る。** 3回目の不一致が誤読で起き得る場合、同じ場所を再測定する、別の場所で確かめる、直ちに拡張する方針を同じ費用で比較する。既知の成功を壊した割合も報告する。
2. **演算の候補を作るところを試す。** 未知の規則を最初からメニューに入れず、現場の観測と整合する規則を提出させる。構文の妥当性、既知観測への一致、既存説と異なる予測、追加実験後の改善を分ける。
3. **モデル変更の判断は保留する。** Museの強みは明示した個数計算の実行。Gemmaの説明付き最終行を同じ基準で残す。専有可能な時間に実験し、出力上限・サーバー待ち・モデル単体の処理時間を分離してから比較する。

## 5. 検証範囲とレビュー順

8件でローカル推論を174回実施し、残る12件は計算実験。Muse74回、Gemma100回。正常終了93、長さ上限75、時間切れ6。正常終了には形式違反も含む。時間切れを除く使用量は入力34,394・出力62,055トークン。最初のサーバー起動後にメモリ不足で失敗した1回は応答未取得で、校正を最初から始める前の環境障害として除いた。待ち時間には別の実験との共有とモデルのロードが含まれる。比較はこの設定と有限の模擬課題に限られる。独立した人との交流や科学法則の発見にはまだ達していない。

まず第2・5・6件でモデルの校正、第10・11・19件で助言を外した後の行動、第16・18・20件で外部観測の価値を確認できる。各報告に再現コマンドを記載した。

| PR | 研究報告 | 記録 |
|---|---|---|
| [#232](https://github.com/TheIllusionOfLife/open_world_discovery/pull/232) | [校正メニューの重複と、記号の癖だけで得られる成績を測る](muse_menus_report.md) | [計画](muse_menus_protocol.md) · [結果](evidence/muse_menus.json) |
| [#233](https://github.com/TheIllusionOfLife/open_world_discovery/pull/233) | [同じ予算でMuseとGemmaはどこまで実験を選べるか](muse_session_report.md) | [計画](muse_session_protocol.md) · [結果](evidence/muse_session.json) · [応答](evidence/muse_session.jsonl) |
| [#234](https://github.com/TheIllusionOfLife/open_world_discovery/pull/234) | [待ち時間と未回答時の代替方法で校正結果はどれだけ変わるか](muse_deadline_report.md) | [計画](muse_deadline_protocol.md) · [結果](evidence/muse_deadline.json) |
| [#235](https://github.com/TheIllusionOfLife/open_world_discovery/pull/235) | [Gemmaの未完答は思考を外すか、上限を倍にすると解消するか](muse_budget_report.md) | [計画](muse_budget_protocol.md) · [結果](evidence/muse_budget.json) · [応答](evidence/muse_budget.jsonl) |
| [#236](https://github.com/TheIllusionOfLife/open_world_discovery/pull/236) | [独立した最終行を読むとGemmaの校正結果は変わるか](muse_line_report.md) | [計画](muse_line_protocol.md) · [結果](evidence/muse_line.json) · [応答](evidence/muse_line.jsonl) |
| [#237](https://github.com/TheIllusionOfLife/open_world_discovery/pull/237) | [同じ新規8問でMuseの優位は最終行採点でも残るか](muse_match_report.md) | [計画](muse_match_protocol.md) · [結果](evidence/muse_match.json) · [応答](evidence/muse_match.jsonl) |
| [#238](https://github.com/TheIllusionOfLife/open_world_discovery/pull/238) | [初手の正解数は、観測後の適応と最終予測にどれだけ効いたか](muse_value_report.md) | [計画](muse_value_protocol.md) · [結果](evidence/muse_value.json) |
| [#239](https://github.com/TheIllusionOfLife/open_world_discovery/pull/239) | [予測対象が限られると最初に何を測るべきか](muse_arena_report.md) | [計画](muse_arena_protocol.md) · [結果](evidence/muse_arena.json) |
| [#240](https://github.com/TheIllusionOfLife/open_world_discovery/pull/240) | [助言なしで2回の検査方針を決めると、どの失敗が残るか](muse_draft_report.md) | [計画](muse_draft_protocol.md) · [結果](evidence/muse_draft.json) · [応答](evidence/muse_draft.jsonl) |
| [#241](https://github.com/TheIllusionOfLife/open_world_discovery/pull/241) | [自分の練習結果、固定助言、個別の比較記録から何を残すか](muse_coach_report.md) | [計画](muse_coach_protocol.md) · [結果](evidence/muse_coach.json) · [応答](evidence/muse_coach.jsonl) |
| [#242](https://github.com/TheIllusionOfLife/open_world_discovery/pull/242) | [助言を外して残した2文字は新しい装置で予測を改善するか](muse_carry_report.md) | [計画](muse_carry_protocol.md) · [結果](evidence/muse_carry.json) |
| [#243](https://github.com/TheIllusionOfLife/open_world_discovery/pull/243) | [未回答の置き換えで、個別助言の利得はどこまで動くか](muse_bounds_report.md) | [計画](muse_bounds_protocol.md) · [結果](evidence/muse_bounds.json) |
| [#244](https://github.com/TheIllusionOfLife/open_world_discovery/pull/244) | [誤読と偏った真相の下で、2手目の適応を止めるべきか](muse_drift_report.md) | [計画](muse_drift_protocol.md) · [結果](evidence/muse_drift.json) |
| [#245](https://github.com/TheIllusionOfLife/open_world_discovery/pull/245) | [未知の複合規則を見抜けないまま検査に成功していないか](muse_blind_report.md) | [計画](muse_blind_protocol.md) · [結果](evidence/muse_blind.json) |
| [#246](https://github.com/TheIllusionOfLife/open_world_discovery/pull/246) | [候補の一括拡張と正しい現場情報はどれだけ異なるか](muse_expand_report.md) | [計画](muse_expand_protocol.md) · [結果](evidence/muse_expand.json) |
| [#247](https://github.com/TheIllusionOfLife/open_world_discovery/pull/247) | [現場役が持ち込む2件の観測から、新しい演算を選べるか](muse_witness_report.md) | [計画](muse_witness_protocol.md) · [結果](evidence/muse_witness.json) · [応答](evidence/muse_witness.jsonl) |
| [#248](https://github.com/TheIllusionOfLife/open_world_discovery/pull/248) | [追加の1測定で別装置からの助言を拒めるか](muse_admit_report.md) | [計画](muse_admit_protocol.md) · [結果](evidence/muse_admit.json) |
| [#249](https://github.com/TheIllusionOfLife/open_world_discovery/pull/249) | [普段の検査を続ける場合と診断を優先する場合の損益分岐はどこか](muse_mix_report.md) | [計画](muse_mix_protocol.md) · [結果](evidence/muse_mix.json) |
| [#250](https://github.com/TheIllusionOfLife/open_world_discovery/pull/250) | [保存した規則を読んだ本人は実際に観測後の手を変えられるか](muse_execute_report.md) | [計画](muse_execute_protocol.md) · [結果](evidence/muse_execute.json) · [応答](evidence/muse_execute.jsonl) |
| [#251](https://github.com/TheIllusionOfLife/open_world_discovery/pull/251) | [助言なしで残った利得と、未知の規則を追加する価値を再検証する](muse_final_report.md) | [計画](muse_final_protocol.md) · [結果](evidence/muse_final.json) |
