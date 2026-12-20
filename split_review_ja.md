# 異論から対立仮説を作り、見分ける実験を設計できたか

[Issue #80](https://github.com/TheIllusionOfLife/open_world_discovery/issues/80) · [前回の総括](forge_review_ja.md) · [当初の見通し](split_plan.md) · [事前に固定した最終判定](split_lock_protocol.md) · [最終結果](evidence/split_transfer.json)

**外から与える情報を具体的な行動に翻訳すると、Gemmaの提案は変わった。対話が終わった後に初案よりよい測定ができるという証拠は得られなかった。** 次の研究では、外から来る情報のうち「自分の説明が漏らしていた事実」と「人に代わりに計算してもらった答え」を別々に操作したい。

## 1. 何をもって上達とするか

前回、正しい反例を示しても8系列の変更は実質1種類だった。今回は、最初に別の説明と検査を対で作る能力を調べた。次に、手元の仮説が全て間違っている状況を作った。最後に、追加データを1件だけ選んだ後の予測誤りで、役に立つ知識を保存できたかを測った。

Codexが保守員、監査員、利用者などを演じ、ローカルのGemma 4 26Bに具体的な事例や意見を与えた。温度0、重み固定。11件の推論実験で348応答、入力40,722・出力2,945トークンを記録した。残る9件は計算実験。形式違反も含めて数えた。学んだ内容をモデルの外に式として保存し、最終検証では式だけを実行した。

## 2. 最終結果

[CPUの性能と自転車の利用数](probe_field_protocol.md) が、既知8件の中央値を超えるかを予測した。評価群の特徴は既知で、正解は採点まで使わない。候補12件から1件を選んで正解を追加した。二値化した特徴の正負、2特徴の論理積、定数を候補にし、既知の誤りが最小の候補で多数決した。同票は負とした。測定の選択が同点なら対象となる測定の誤り率を平均した。

各分野3群×64抽出。CPUは取得用92機種、別メーカーの24・36・57機種で評価。自転車は2011年を取得用、2012年を4か月ずつ評価。過去に利用したデータを別の分類課題として使った。過去の回帰実験とは単位が違う。実際の未来の天候を当てる実験でもない。

| 測定方法 | CPU 誤り率 | 自転車 誤り率 |
|---|---:|---:|
| 無測定 | 23.65% | 42.61% |
| 一様に1件測る | 22.70% | 41.93% |
| Gemmaの初案を維持 | 21.81% | 41.13% |
| 修正候補だけ見せ、成績は隠す | 22.03% | 41.36% |
| 改善量と悪化量を別々に表示 | 22.18% | 41.09% |
| **差し引きと改善方向を明記** | **21.92%** | **41.16%** |
| 改善方向を逆に伝える | 22.60% | 41.54% |
| 同じ候補を開発成績で機械選抜 | 21.79% | 41.12% |
| 現在の仮説の票割れ D | 22.58% | 41.45% |
| 追加ラベル次第で予測の変わる対象割合 C | 21.27% | 40.38% |
| 同じ割合を全二値入力で計算 S | 21.47% | 40.71% |
| 65本の線形式から開発成績で選抜 | 21.54% | 40.23% |
| 正解を見てから測定を選んだ参考値 | 17.28% | 33.68% |

[第19件](split_lock_report.md) で、初案・成績なし・逆方向・機械選抜・Dに対し、両分野で全て0.3ポイント以上改善することを主判定にした。差し引きの明記は逆方向に対してCPUで0.69、自転車で0.38ポイント良かったが、初案より0.11、0.03ポイント悪く、主判定は未達。各式の選択が同じかは最高点の候補集合で判定し、機械との一致はCPU92.9%、自転車90.5%だった。

- 群を一つずつ外すと、初案に対する利得はCPUで−0.258〜+0.058、自転車で−0.067〜−0.005ポイント。初案を一つずつ外すと−0.205〜+0.036、−0.158〜+0.132。小さな差の向きは安定しない。
- 無測定との差を抽出単位で正負に分けると、明記した方式の改善量と悪化量はCPUで3.02と1.30、自転車で3.99と2.54ポイント。第14件の対象単位の集計とは異なる。
- 最終評価は同じ抽出を共有する。5初案×正逆2順は独立な10実験ではない。データセットも2つに限る。少差の同等性も、大規模な研究一般への外挿も主張できない。Cと線形式は次回の強い対照候補とする。

## 3. どこで差が生まれたか

### 別の説明と検査を同時に作る

[第1件](split_pair_report.md) は5個のスイッチから2個の組を発案し、現行説と予測が割れる設定を出す課題。40回答中15件が別の整合案で、検査まで通ったのは8件。例えばABとCDのどちらでも全灯なら両方が点灯する。CDだけオンにすれば両者を見分けられる。[第2件](split_rescue_report.md) で検査だけを機械に任せても15/40、規則だけを最適化しても12/40だった。

[第3件](split_ledger_report.md) の短い自由回答は30件とも説明途中で出力が切れた。[第4件](split_menu_report.md) は60件全て形式が有効になったが、選択記号は末尾4つに集中した。禁止した組を避けるだけの対照で、正誤の差が観測以上になる確率は[第5件](split_null_report.md) で0.69。これは特定の無作為抽出モデルでの参照値である。

### 何を壊したかを特定してから伝える

[第6件](split_guard_report.md) で30件全てが指摘された失敗を直したが、22件が既知の点灯例を壊した。守るよう指定した不点灯例は、もともと壊れていなかった。保守員が点灯時にオフだった線を名指しすると、[第7件](split_translate_report.md) で整合が5/10から8/10、[第8件](split_rewire_report.md) の別配置でも1/10から9/10になった。後者で適切な検査まで自作できたのは翻訳だけでは0件、手順も伝えると6件。具体的な制約を読み取ることと、その検証方法を考えることには差がある。

### 残った候補が全て誤っていても、矛盾は出ないことがある

[第9件](split_outside_report.md) では2線説に最適な検査が、真相が3線のときに予測誤りを6.25%から12.50%に増やした。候補が空になることはなかった。[第10件](split_safe_report.md) で3線説まで含め、同票消灯・固定2回で3.13%へ低下。ただし[第11件](split_noise_report.md) の4線真相では無検査の多数決が偶然完全で、同じ検査が12.50%に悪化させた。

[第12件](split_inspector_report.md) は推定側に4線まで含めた。検査担当に4線の可能性を注意するだけでは10.14%で無作為9.11%に及ばず、1線ずつ切る手順を教えると7.50%。この手順と辞書は実験者が供給している。

### 現在の意見が揃っていても、再学習で予測が動く

[第13件](split_field_report.md) と [第14件](split_damage_report.md) は燃費・ワイン・コンクリートで比較。最良仮説が1つだった51抽出で、票割れによる純改善は0.09ポイント、Cは0.64、Sは1.40だった。1件追加するとそれまで次点だった仮説が追いつくため、現在の候補同士の違いだけでは測定価値を見落とす。

[第15件](split_author_report.md) は24案中16案が有効。[第16件](split_select_report.md) で各6案を評価する条件にすると、線形探索31.57%に対して最も良かった無助言でも32.21%。[第17件](split_revise_report.md) の自由修正では除算や小数など16/24件が無効で初案を維持した。初案の重複を外し、機械で1演算子だけ変えた有効な修正を提示したのが [第18件](split_ballot_report.md)。機械との選択一致は数値の併記で4/10、[第19件](split_lock_report.md) で差し引きと改善方向を伝えると8/10。最後の比較には外部が作った候補と計算の寄与が大きい。

### 同じ入力を一度だけ数えた場合

全348応答は呼び出しの総数である。最終結果の後に実験内で要求本文を照合したところ、同一要求を一度だけ数えると335件だった。重複時の出力と停止理由は全て一致した。次の値は[事後監査](evidence/split_transfer.json)の sensitivity 欄に保存した。

- 第12件は現行説を入力に含めなかったため、10装置で異なる履歴は7種類。各1回に限ると無助言10.81%、注意9.72%、手順7.44%、無作為9.11%となり、具体手順だけが基準を満たした。
- 第15件で予定した定義順6通りは、乱数種3と4が同じ順序となり実質5通り。各役5回に限ると有効は計13/20、利用者32.04%で、単独Dの31.75%に届かない。第16件の線形探索も5試行に合わせると31.58%で、各役の選抜結果を上回った。
- 第18件以降の比較用初案はすでに重複を除いた5種類を使用。最終判定とその数値は変更していない。

## 4. 次の研究で優先すること

1. **自分の仮説集合にない観測を持ち込む。** 現場役は追加の説明や答えを与えず、通常の候補では予測しにくい具体例を1つ提供する。無作為な例、同じ例の再提示、故意に誤った例を同予算で比較する。
2. **仮説を増やす責任を分ける。** Gemmaの新規提案、機械による辞書拡張、両者の組合せを交差させる。元の辞書で説明できたケースを壊した数も数える。候補数、実行できた数、異なる予測を返す数を分ける。
3. **会話後に残った利得で判定する。** Cと線形探索を含む対照を先に固定し、今回使った分野以外で再試験する。対話中の指示への追従と、後から単独で発案できた回数を分けて報告する。

## 全20件のレビュー順

まず第6〜8件で退行の診断、第9〜12件で仮説が不足したときの反転、第18〜20件で最終検証の比較対象を確認できる。各研究報告の末尾に再現コマンドを記載した。

| PR | 研究報告 | 記録 |
|---|---|---|
| [#211](https://github.com/TheIllusionOfLife/open_world_discovery/pull/211) | [既知の観測を説明する別の規則と、両者を見分ける検査を同時に作れるか](split_pair_report.md) | [計画](split_pair_protocol.md) · [結果](evidence/split_pair.json) · [応答](evidence/split_pair.jsonl) |
| [#212](https://github.com/TheIllusionOfLife/open_world_discovery/pull/212) | [失敗は仮説と検査のどちらを直せば救えるか](split_rescue_report.md) | [計画](split_rescue_protocol.md) · [結果](evidence/split_rescue.json) |
| [#213](https://github.com/TheIllusionOfLife/open_world_discovery/pull/213) | [現場担当者の消去記録は、別の仮説を作る助けになるか](split_ledger_report.md) | [計画](split_ledger_protocol.md) · [結果](evidence/split_ledger.json) · [応答](evidence/split_ledger.jsonl) |
| [#214](https://github.com/TheIllusionOfLife/open_world_discovery/pull/214) | [候補を示した後でも消去情報に価値があるか](split_menu_report.md) | [計画](split_menu_protocol.md) · [結果](evidence/split_menu.json) · [応答](evidence/split_menu.jsonl) |
| [#215](https://github.com/TheIllusionOfLife/open_world_discovery/pull/215) | [除外を守るだけで成績差と仮説の多様性を説明できるか](split_null_report.md) | [計画](split_null_protocol.md) · [結果](evidence/split_null.json) |
| [#216](https://github.com/TheIllusionOfLife/open_world_discovery/pull/216) | [誤りの指摘に守るべき成功を添えると修正は安全になるか](split_guard_report.md) | [計画](split_guard_protocol.md) · [結果](evidence/split_guard.json) · [応答](evidence/split_guard.jsonl) |
| [#217](https://github.com/TheIllusionOfLife/open_world_discovery/pull/217) | [壊れた成功例を保守員が言葉で読み直すと退行が減るか](split_translate_report.md) | [計画](split_translate_protocol.md) · [結果](evidence/split_translate.json) · [応答](evidence/split_translate.jsonl) |
| [#218](https://github.com/TheIllusionOfLife/open_world_discovery/pull/218) | [除外の翻訳効果は、失敗の構造が変わっても再現するか](split_rewire_report.md) | [計画](split_rewire_protocol.md) · [結果](evidence/split_rewire.json) · [応答](evidence/split_rewire.jsonl) |
| [#219](https://github.com/TheIllusionOfLife/open_world_discovery/pull/219) | [説明候補が間違っているとき、よい検査は予測を改善するか](split_outside_report.md) | [計画](split_outside_protocol.md) · [結果](evidence/split_outside.json) |
| [#220](https://github.com/TheIllusionOfLife/open_world_discovery/pull/220) | [3線を想定に戻せば、悪化させずに2線を改善できるか](split_safe_report.md) | [計画](split_safe_protocol.md) · [結果](evidence/split_safe.json) |
| [#221](https://github.com/TheIllusionOfLife/open_world_discovery/pull/221) | [固定した検査は、持続する誤読と新たな辞書外の真相に耐えるか](split_noise_report.md) | [計画](split_noise_protocol.md) · [結果](evidence/split_noise.json) |
| [#222](https://github.com/TheIllusionOfLife/open_world_discovery/pull/222) | [未知説への注意と検査の手順、どちらを渡せば退行を抑えられるか](split_inspector_report.md) | [計画](split_inspector_protocol.md) · [結果](evidence/split_inspector.json) · [応答](evidence/split_inspector.jsonl) |
| [#223](https://github.com/TheIllusionOfLife/open_world_discovery/pull/223) | [仮説が割れる事例を1件測ると、実データでも予測が改善するか](split_field_report.md) | [計画](split_field_protocol.md) · [結果](evidence/split_field.json) |
| [#224](https://github.com/TheIllusionOfLife/open_world_discovery/pull/224) | [同じ予測変更でも、正した誤りと壊した成功は何件ずつか](split_damage_report.md) | [計画](split_damage_protocol.md) · [結果](evidence/split_damage.json) |
| [#225](https://github.com/TheIllusionOfLife/open_world_discovery/pull/225) | [測定の利益と退行の両方を見越した選択式を作れるか](split_author_report.md) | [計画](split_author_protocol.md) · [結果](evidence/split_author.json) · [応答](evidence/split_author.jsonl) |
| [#226](https://github.com/TheIllusionOfLife/open_world_discovery/pull/226) | [同じ6試行なら、役ごとの提案と単純な係数探索のどちらを残すべきか](split_select_report.md) | [計画](split_select_protocol.md) · [結果](evidence/split_select.json) |
| [#227](https://github.com/TheIllusionOfLife/open_world_discovery/pull/227) | [成功と失敗を併記した監査は、単独再考よりよい修正を生むか](split_revise_report.md) | [計画](split_revise_protocol.md) · [結果](evidence/split_revise.json) · [応答](evidence/split_revise.jsonl) |
| [#228](https://github.com/TheIllusionOfLife/open_world_discovery/pull/228) | [変更の構文を保証したら監査の向きを判断できるか](split_ballot_report.md) | [計画](split_ballot_protocol.md) · [結果](evidence/split_ballot.json) · [応答](evidence/split_ballot.jsonl) |
| [#229](https://github.com/TheIllusionOfLife/open_world_discovery/pull/229) | [差し引いた監査を言葉で伝えると別分野で何が残るか](split_lock_report.md) | [計画](split_lock_protocol.md) · [結果](evidence/split_lock.json) · [応答](evidence/split_lock.jsonl) |
| [#230](https://github.com/TheIllusionOfLife/open_world_discovery/pull/230) | [翻訳した異論を使って選んだ測定式は、助言のない別の課題で役立つか](split_transfer_report.md) | [計画](split_transfer_protocol.md) · [結果](evidence/split_transfer.json) |
