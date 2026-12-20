# 自分で次の測定を決められるか

[前の20件](lens_review_ja.md) · [当初の計画](probe_plan.md) · [最終検証](probe_synthesis_report.md) · [記録と集計](evidence/probe_synthesis.json)

目標は、AI同士の対話が行き詰まったとき、違う視点や実測から何を調べ直すべきかを学び、次の課題を自力で解ける範囲を広げること。前回はプログラムが比較すべき事例を用意した。今回はGemmaが観測前に測定を選び、その後の予測をどれだけ良くできるかを試した。

**今回の条件では、自分でより良い測定を設計する能力が経験で向上したとは確認できなかった。** 役割を変えると、反証の受け入れや測定計画は変わる。しかし、誤った助言にも同様に反応する。次の実験で残す価値があるのは、計算した成功確率を渡す方法と、検証済みの訂正を必要な場所だけに適用する方法。どちらも支援を外した後の能力は未確認。

## どこで進歩に見える差が生まれたか

### 1. 反応を増やすだけで正しくなるか

- [#153](probe_veto_report.md) で監査役を演じ、反証に従って仮説を撤回した数は3件から10件に増えた。証拠が支持しているのに撤回した数も0件から9件に増えた。各12件。未知点での正答は58.3%から59.7%にとどまった。
- [#156](probe_gates_report.md) で仮説ごとの予測を集計して渡すと、半々に分ける測定は9/18から18/18に増えた。最終的な予測誤差の変化は12.690から12.536と小さく、XOR回路では悪化した。候補を半分にする測定と、予測したい領域で重要な違いを見分ける測定は一致しないことがある。
- [#157](probe_invent_report.md) では技師の助言で3測定の誤差が8.89から7.50に下がった。全560通りの平均は6.31、固定案は4.73。無助言だけを比較相手にすると、すでに使える簡単な手順との差を見落とす。

### 2. 測定から何を読み取ったか

[#160](probe_revision_report.md) では自分で選んだ観測から12件中10件で正しい数式が一意に決まった。最初の符号回答では1件だけ正答し、11件で形式違反があった。追加の16択では全て有効になったが正答は0件。計算で矛盾する候補を除いて示すと5件に増えた。強制選択の60回答中39回答が先頭だったため、推論と回答形式の影響はまだ分離しきれていない。

### 3. 試行を重ねた効果を誰が生み出したか

予測誤差は小さいほど良い。練習中に案を作る際に見せる情報を変え、列の右側では全条件とも外部の採点器が真の練習誤差で一つを選んだ。値は選抜に使わなかった配線集合での平均。

| 実験 | 見せた情報 | 最終案 | 練習で選抜した案 |
|---|---|---:|---:|
| [#163](probe_practice_report.md) 5入力 | 履歴のみ | 10.971 | 7.102 |
| 同上 | 正しい得点 | 6.261 | 4.278 |
| 同上 | 逆にした得点 | 5.099 | 4.278 |
| [#169](probe_replica_report.md) 6入力 | 履歴のみ | 8.469 | 8.469 |
| 同上 | 正しい得点 | 8.305 | 7.913 |
| 同上 | 逆にした得点 | 7.999 | 7.648 |
| 同上 | 正しい得点と失敗例 | 8.861 | 8.449 |

最初の好成績を受け、装置の論理や予算を変えて再検証した。正しい得点を見た最終案が履歴のみと逆得点の両方に勝ったのは6局面中1つ。同数の無作為5案から選抜すると平均5.581だった。無作為案の平均6.501も強い。案を多様に作って検証するだけで生まれる差を引いた後に、正しい得点を読んだ効果は残らなかった。回路によって難易度が違うので、実験間の数値差を成長量に換算できない。

### 4. 正しい情報をどのように残すか

[#167](probe_memory_report.md) の書式を整えた追加検証では、Gemmaが選んだ2行だけを検査し、正答でそこだけ直すと4本の線が全て正しい割合は11.0%から24.6%に上がった。同じ情報で全体を再生成すると9.1%。見せなかった行で20件を直し、26件を新たに間違えた。どこが誤りか知る検査係の局所修正は42.8%だが、検査箇所の特定に正解が必要になる。

そこで [#168](probe_budget_report.md) は検査費を課した。24条件での平均純得点は無助言50.00、経理担当の助言49.11、成功確率を計算して提示60.78。常に検査を見送ると57.01、各条件で最適な検査を選ぶと75.50。確率の計算を誰が行うかが結果に影響する。

## 実測での最終検証

[データの加工と出典](probe_field_protocol.md) は UCI の [Computer Hardware](https://doi.org/10.24432/C5830D) と [Bike Sharing](https://doi.org/10.24432/C5W894)。最初の集団で過去の成績を記録し、二つ目で取得後の採否を検討した。[最後の集団](probe_synthesis_protocol.md) は5社57機種と2012年9〜12月の122日。各24抽出で、既知の12行に追加する3行を3組から選んだ。対象の特徴量を使い、正解値は全選択を決めてから採点に用いた。

追加前の平均絶対誤差を各抽出で100とし、追加後の比を平均した。小さいほど良い。CPU性能は対数変換後、自転車は日単位の利用件数。3近傍回帰は全条件で共通。

| 追加する3行の選び方 | CPU | 自転車 |
|---|---:|---:|
| 無助言 | 97.60 | 99.26 |
| 利用者代表の助言 | **95.25** | 99.70 |
| 利用者代表と正しい過去成績 | 97.76 | 100.37 |
| 利用者代表と列の対応をずらした成績 | 98.65 | 100.14 |
| 過去の3方策中の最良を機械的に適用 | 97.87 | 98.72 |
| 無作為の期待値 | 98.70 | 99.93 |
| 既知の近傍ラベルのばらつき最大 | 95.43 | **98.27** |
| 正解を見た後の最良値（運用不可） | 91.24 | 95.69 |

過去成績は距離、対象への近さの改善、近傍のばらつきの各指標が最大になる組を選んだ場合の平均誤差。正しい記録を足して利用者だけの選択から変わったのはCPUで6件、そのうち改善は1件。自転車では13件中5件。1社または1か月ずつ除いても、全9通りで利用者だけのほうが良かった。過去の記録自体が12抽出の平均で不確かであり、現在の集団には合わない可能性がある。記録を解釈する能力だけを原因にできない。

追加後に既知12行で一つ抜き検証を行い、改善した場合だけ採用すると、正しい記録付きの誤差は97.53と100.17。CPUと自転車で悪化を各3件回避した一方、改善する1件と4件も逃した。主判定の「両分野で5対照全てに1以上の改善」は満たさなかった。

## 次の研究で優先すること

1. **情報を渡す前に、その情報を使う価値を測る。** 今回はばらつき最大が3方策中両分野で最良だった。これは事後に見つけた候補。新しいデータで固定して、無作為、対象への距離短縮、追加なしと比べる。同じ取得費でどの方策も改善しない場合は、データを買い足す問題設定から見直す。
2. **現場からの異論を一つの検証可能な予測にする。** 例えば保守員が「この装置だけ測定が逆になる」と指摘し、Gemmaが自力で検証場所を決める。真の指摘、別装置に当てはまる指摘、無助言を比較する。調査費を引いた改善と誤った指摘への追従を同時に記録する。
3. **助言を取り去った翌課題を主判定にする。** 提案数と採点予算を揃え、同じ採点器に無作為案も通す。得られた訂正を局所的に残す場合、全体を書き換える場合、記憶なしの場合を比べる。未経験の装置で正しく直した数が新たな誤りを超え、選抜した無作為案も上回ることを要求する。

## どこまで言えるか

- Codexが技師、監査役、利用者などを演じた。役割の文言、課題、計算器、選抜規則は実験者が用意した。実在の人からの助言、独立に発展する外部集団との交流、新しい科学法則の発見は検証していない。
- Gemma 4 26Bの重みを固定し、温度0で1,629回呼び出した。記録は入力202,794、出力13,144トークン。再提示や書式検証を含む。出力長の制約や選択肢の位置の影響があり、別モデルや長い思考時間に一般化できない。
- 20件は結果を見て次の問いを変えた連続研究。配線集合やデータを共有し、役割ごとの文面も限られる。同一データの抽出や除外を独立した追試に数えない。事前の判定は次に進む目安であり、有意差検定ではない。
- 各報告末尾のコマンドは保存済みの要求・応答から再集計する。新しい推論を実行するには別の出力先に記録する。最終実験で過去19件のモデル識別子、実行環境、キー重複、回数、トークン数を検査し、最終分は実行セッションから合算した。

## 20件のレビュー順

各行の研究名から、実験結果、別の説明、次に選んだ問いを読める。最初に [#163](probe_practice_report.md) と [#169](probe_replica_report.md) の対照を比較し、[#170](probe_synthesis_report.md) の実測結果を確認すると、提案と選抜の違いを追いやすい。

| PR | 研究と振り返り | 資料 |
|---|---|---|
| [#151](https://github.com/TheIllusionOfLife/open_world_discovery/pull/151) | [一つの測定で別の入力への予測を改善できるか](probe_design_report.md) | [計画](probe_design_protocol.md) · [結果](evidence/probe_design.json) |
| [#152](https://github.com/TheIllusionOfLife/open_world_discovery/pull/152) | [分割の均等さと予測目的が衝突しても有益な測定を選べるか](probe_goal_report.md) | [計画](probe_goal_protocol.md) · [結果](evidence/probe_goal.json) |
| [#153](https://github.com/TheIllusionOfLife/open_world_discovery/pull/153) | [仮説を撤回する条件を宣言した後、本当に反証を受け入れるか](probe_veto_report.md) | [計画](probe_veto_protocol.md) · [結果](evidence/probe_veto.json) |
| [#154](https://github.com/TheIllusionOfLife/open_world_discovery/pull/154) | [結果を見て次の測定を選ぶ方策は固定計画を超えるか](probe_branch_report.md) | [計画](probe_branch_protocol.md) · [結果](evidence/probe_branch.json) |
| [#155](https://github.com/TheIllusionOfLife/open_world_discovery/pull/155) | [再測定と代替測定を装置の精度に応じて使い分けられるか](probe_noise_report.md) | [計画](probe_noise_protocol.md) · [結果](evidence/probe_noise.json) |
| [#156](https://github.com/TheIllusionOfLife/open_world_discovery/pull/156) | [回路の予測を自分で導く条件と外部の計算支援を比較する](probe_gates_report.md) | [計画](probe_gates_protocol.md) · [結果](evidence/probe_gates.json) |
| [#157](https://github.com/TheIllusionOfLife/open_world_discovery/pull/157) | [自由設計した3測定は配線を特定し未観測領域を予測できるか](probe_invent_report.md) | [計画](probe_invent_protocol.md) · [結果](evidence/probe_invent.json) |
| [#158](https://github.com/TheIllusionOfLife/open_world_discovery/pull/158) | [想定外の配線と出力反転を見抜くための測定は違うか](probe_fault_report.md) | [計画](probe_fault_protocol.md) · [結果](evidence/probe_fault.json) |
| [#159](https://github.com/TheIllusionOfLife/open_world_discovery/pull/159) | [数値法則を見分ける測定点を自分で設計できるか](probe_surface_report.md) | [計画](probe_surface_protocol.md) · [結果](evidence/probe_surface.json) |
| [#160](https://github.com/TheIllusionOfLife/open_world_discovery/pull/160) | [自分で選んだ測定を使って暫定式を修正できるか](probe_revision_report.md) | [計画](probe_revision_protocol.md) · [結果](evidence/probe_revision.json) |
| [#161](https://github.com/TheIllusionOfLife/open_world_discovery/pull/161) | [未知メーカーと未使用期間の予測に効く測定対象を選べるか](probe_field_report.md) | [計画](probe_field_protocol.md) · [結果](evidence/probe_field.json) |
| [#162](https://github.com/TheIllusionOfLife/open_world_discovery/pull/162) | [測定後の採否判断で未知のメーカー・季節の悪化を防げるか](probe_adopt_report.md) | [計画](probe_adopt_protocol.md) · [結果](evidence/probe_adopt.json) |
| [#163](https://github.com/TheIllusionOfLife/open_world_discovery/pull/163) | [自分の実験の採点と失敗例から測定手順を改善できるか](probe_practice_report.md) | [計画](probe_practice_protocol.md) · [結果](evidence/probe_practice.json) |
| [#164](https://github.com/TheIllusionOfLife/open_world_discovery/pull/164) | [成功例と失敗例を新しい装置の操作に翻訳できるか](probe_rewire_report.md) | [計画](probe_rewire_protocol.md) · [結果](evidence/probe_rewire.json) |
| [#165](https://github.com/TheIllusionOfLife/open_world_discovery/pull/165) | [古い作業指示と今の校正記録が衝突したときに判断を変えられるか](probe_trust_report.md) | [計画](probe_trust_protocol.md) · [結果](evidence/probe_trust.json) |
| [#166](https://github.com/TheIllusionOfLife/open_world_discovery/pull/166) | [1本の線の校正経験から未知の装置で動く手順を作れるか](probe_compile_report.md) | [計画](probe_compile_protocol.md) · [結果](evidence/probe_compile.json) |
| [#167](https://github.com/TheIllusionOfLife/open_world_discovery/pull/167) | [2件の訂正を残すとき、以前できたことを壊さずに改善できるか](probe_memory_report.md) | [計画](probe_memory_protocol.md) · [結果](evidence/probe_memory.json) |
| [#168](https://github.com/TheIllusionOfLife/open_world_discovery/pull/168) | [測定を追加する価値を費用と故障の相関から判断できるか](probe_budget_report.md) | [計画](probe_budget_protocol.md) · [結果](evidence/probe_budget.json) |
| [#169](https://github.com/TheIllusionOfLife/open_world_discovery/pull/169) | [新しい回路でも、経験から学ぶ効果と良い案の保存を分離できるか](probe_replica_report.md) | [計画](probe_replica_protocol.md) · [結果](evidence/probe_replica.json) |
| [#170](https://github.com/TheIllusionOfLife/open_world_discovery/pull/170) | [過去の成績と利用者の助言を合わせ、未知の集団で有効な追加測定を選べるか](probe_synthesis_report.md) | [計画](probe_synthesis_protocol.md) · [結果](evidence/probe_synthesis.json) |
