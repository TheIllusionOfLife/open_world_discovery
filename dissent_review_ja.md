# 外からの異論は、次の測定を良くしたか

[Issue #80](https://github.com/TheIllusionOfLife/open_world_discovery/issues/80) · [前回の総括](probe_review_ja.md) · [初期計画](dissent_plan.md) · [最終検証](dissent_crossing_report.md) · [実験記録](evidence/dissent_crossing.json)

外から来る異論を手がかりに、自分の判断を検証し、助言がなくなった後でも初めて見る問題を解く力を伸ばせるか。今回はCodexが検査員、利用者、経理担当、施工担当などを演じ、異なる立場からGemmaに測定方法の提案や過去の失敗を伝えた。

**最終検証で、助言を受けた手順は無助言と同点だった。** 実測で有用な手順は見つかった。手順の具体的な伝え方で実行の正確さも変わった。しかし、助言を外した後に自力でできることが増えたとは今回も確認できなかった。

## 最終検証から読む

[第19件](dissent_ballot_report.md) で燃費・ワイン・コンクリートの前半144抽出を使い、あらかじめ用意した3つの測定方策から1つを保存させた。選択記号の割当てを変えた8回で、無助言と実績付き助言は全て「予測したい対象から最寄りの測定点への距離を平均で最も短くする3点」を選んだ。前半の成績で機械的に選んでも同じだった。ここで主比較が同点になることは確定した。

[第20件](dissent_crossing_protocol.md) では、この研究でまだ採点していない風洞と船型の各4群で24回ずつ抽出した。既知12点から始め、候補3組のうち1組3点を選び、測定値を加える。これを3回繰り返した。予測対象の特徴量は既知で、正解は採点にのみ利用した。表は初期の3近傍回帰の平均絶対誤差を各抽出で100とした比の平均。小さいほど良い。

| 測定方策 | 風洞 1回 | 風洞 3回 | 船型 1回 | 船型 3回 |
|---|---:|---:|---:|---:|
| 無作為の期待値 | 98.79 | 95.62 | 94.45 | 83.97 |
| 近傍の値のばらつき最大 | 98.94 | 95.96 | 95.17 | 84.82 |
| 予測の票が最も割れる場所 | 99.00 | 94.87 | 95.38 | 86.45 |
| 距離短縮（無助言・実績付き助言・前半最良） | 98.81 | **94.42** | 93.31 | **79.91** |
| 元の文章メモを別の記号割当てで再読 | 98.86 | 95.00 | 94.01 | 81.75 |
| メモから選択記号を除去して再読 | 98.81 | 94.42 | 93.31 | 79.91 |
| 正解を見て経路を選んだ参考値 | 93.82 | 84.59 | 85.23 | 64.98 |

- 3回後、距離短縮は無作為の全27経路の平均より風洞1.20、船型4.05ポイント良い。1群ずつ外すと差は0.50〜1.75と2.53〜5.88。近傍数を1、5に変えても両分野で同じ方向だった。風洞の初回では0.02ポイント悪い。
- 文章メモでは全8件に旧記号が残った。割当てを循環させると3件でばらつき優先に変わった。「Choose B」のような部分を消した場合と、操作の意味だけを渡した場合は全件で距離短縮を選んだ。記号の再利用に注意を促す探索結果。削除で文法や長さも変わるため記号だけの因果効果は特定できない。
- 各PRの連続研究において二つの実測分野は最後まで評価に使わなかった。ただし元のデータは別の研究で利用済み。出典と加工は [風洞と船型](pulse_domains_protocol.md)、[燃費とワイン](lens_world_protocol.md)、[コンクリート](shake_lab_protocol.md) を参照。

**追加検証**　距離の末尾の丸めで、ほぼ等距離にある2点の順位が変わる例を確認した。全距離を小数点以下12桁に丸め、行番号順で同点を解消した場合も記録した。3回後の3近傍で、方策別の誤差のどれかが変わったのは風洞0/96、船型63/96。船型の距離短縮は79.91から79.71、無作為は83.97から83.73に変わった。主比較の同点と無作為に対する優位の方向は変わらない。

## 研究の方向を変えた四つの結果

### 1. 異論を確かめるには費用が掛かる

前回は近傍値のばらつきが大きい場所を測る方法が有望だった。[第1件](dissent_field_report.md) では3分野とも距離短縮が勝った。二つの方法が違う場所を選ぶ場合に、両方を試して予測が割れる4点だけを検証したのが [第4件](dissent_disagree_report.md)。誤差は距離短縮固定97.03、無作為検証96.96、差が大きい順95.81。追加の候補3点と検証4点が必要で、損益分岐は1点当たり0.175。仮置きした費用0.25ではコンクリートだけが回収できた。

### 2. 反証を受けて正しく行動を切り替えられる条件は狭い

[第7件](dissent_tree_report.md) で読み違いと検査費を組み合わせ、全108条件のうち40条件で、最初の結果に応じて次を変えると最良の固定計画より損失が0.05以上減ることを確認した。[第8件](dissent_retest_report.md) では陰性で再検査、陽性で移動することが正解の7設定で、正しい忠告を伝えても両結果に正しく対応したのは0件だった。

[第9件](dissent_layout_report.md) で、プログラムが計算した損失を説明文に置くと長文も短文も1/7、行動の隣に置くと両方7/7。しかし [第10件](dissent_meter_report.md) で表示自体に誤りがあるときの点検費用を比べると、同様の表示でも正解12/28。常に点検する16/28を超えなかった。本人が損失の計算を身につけた証拠にはならない。

### 3. 具体的な手順は保存できた。成功例からの発見は弱い

[第11件](dissent_patch_report.md) の4×4の装置では、通報のあった区画の隣を縦横に一つずつ調べると、行、列、小区画に広がる故障を区別できる。誤報と単独故障は区別できない。通報された区画そのものを必ず検査する場合よりも誤りが減った。

[第12件](dissent_neighbors_report.md) で、この手順を施工担当が教えても正しい座標を選べたのは1/16。[第13件](dissent_recipe_report.md) で相対操作を記号で保存させ、座標計算をプログラムに任せると8/8で正しい操作を得た。成功例だけを見せた場合は区切りなしの2文字も認めて1/8。教えた操作を正しく記録する力と、例から手順を発見する力には差がある。

### 4. 訂正には副作用があり、引き継ぎで差が残らない

[第14件](dissent_fleet_report.md) で16台の一部だけ配線が変わると、全台更新の平均誤りは0.332、確認済みだけなら0.224、整合する変更範囲からの多数決は0.196。多数決は未修正を減らす代わりに平均0.67台を誤更新した。[第16件](dissent_incident_report.md) で実際の事故を示すと、退行台数は再考1.35から1.18に減ったが、評価集合との重なりを除いた別事故1.33との差も基準に届かなかった。

[第17件](dissent_handoff_report.md) で32台の新しい系に移ると、自己メモと無記録は同じ誤分類率27.92%。8件のメモは2文面に集中した。[第18件](dissent_third_report.md) の全465対では、さらに1台を無作為に調べると27.29%から22.07%、候補の意見が割れる場所なら21.21%まで下がった。仮説を列挙できた系での追加利得は0.86ポイント。実測で代用した投票は開発3分野の後半で全て無作為に負けた。

## 次に何を続けるか

1. **次の主比較には、無助言と助言で違う計画が生じる問題を用意する。** 開発例だけで両者の行動と固定案の改善余地を確認し、新しい確認例は全件残す。実測の距離短縮は強い固定対照として残す。
2. **測定方法自体を発案させる。** 既知の選択肢を外し、Gemmaが距離や測定値を組み合わせて点検先を決める短い式を作る。無作為な式にも同じ評価回数を割り当て、最後の案と選抜後の案を分ける。外部からの具体的な反例が、誤った反例と比べて次の未経験の課題を改善したか測る。
3. **保存した手順がどこまで適用できるかを同時に記録する。** 既存の誤りを減らした数、壊した数、検証費を必ず分ける。配線が違う装置への適用を保留できるかを試す。実績が同点なら役割の種類だけを増やす研究は保留する。

## 再現性と限界

- 20件のうち14件でローカルGemma 4 26Bを温度0、重み固定で計712回実行した。入力63,052、出力3,567トークン。6件は計算による実験。回数には無効回答と再試行も含む。同一事例の再提示は独立試行に数えない。
- 仮説の集合、助言、選択肢、判定器は実験者が用意した。人間の被験者や別の外部AIの発言は含まない。短い回答の制限、表示位置、課題の対称性に影響される。候補を選ぶことから新しい科学的発見へは隔たりがある。
- 提案ごとに結果を見て次の計画を変更した。前件の記録を再利用するため、20件は独立検定ではない。閾値は次の研究を選ぶ目安。各報告のコマンドは記録から再集計する。推論をやり直す場合は同じモデルのローカルサーバーを使い、稼働中のポートと新しい記録先を指定する。

## 全20件のレビュー順

研究名から結果、解釈、次に選んだ問いへ移動できる。短時間なら第9・10件、第12・13件、第19・20件を対で比較してほしい。

| PR | 研究報告 | 資料 |
|---|---|---|
| [#171](https://github.com/TheIllusionOfLife/open_world_discovery/pull/171) | [ばらつきの大きな地点で測る方法は別分野にも移るか](dissent_field_report.md) | [計画](dissent_field_protocol.md) · [結果](evidence/dissent_field.json) |
| [#172](https://github.com/TheIllusionOfLife/open_world_discovery/pull/172) | [現場の異論と実績が衝突したとき、どの証拠を採用するか](dissent_clash_report.md) | [計画](dissent_clash_protocol.md) · [結果](evidence/dissent_clash.json) · [応答](evidence/dissent_clash.jsonl) |
| [#173](https://github.com/TheIllusionOfLife/open_world_discovery/pull/173) | [少数の現地検証を買うと過去の助言を乗り越えられるか](dissent_onsite_report.md) | [計画](dissent_onsite_protocol.md) · [結果](evidence/dissent_onsite.json) · [応答](evidence/dissent_onsite.jsonl) |
| [#174](https://github.com/TheIllusionOfLife/open_world_discovery/pull/174) | [予測が割れる点に検証を集中すると費用を回収できるか](dissent_disagree_report.md) | [計画](dissent_disagree_protocol.md) · [結果](evidence/dissent_disagree.json) |
| [#175](https://github.com/TheIllusionOfLife/open_world_discovery/pull/175) | [測定予算を3点に戻し、最初の予想外の結果で次の場所を変える](dissent_route_report.md) | [計画](dissent_route_protocol.md) · [結果](evidence/dissent_route.json) · [応答](evidence/dissent_route.jsonl) |
| [#176](https://github.com/TheIllusionOfLife/open_world_discovery/pull/176) | [保守員の故障報告をどこで確かめると修理範囲を特定できるか](dissent_ring_report.md) | [計画](dissent_ring_protocol.md) · [結果](evidence/dissent_ring.json) · [応答](evidence/dissent_ring.jsonl) |
| [#177](https://github.com/TheIllusionOfLife/open_world_discovery/pull/177) | [読み違いと検査費があるとき、反証の後だけ追加検査する価値はあるか](dissent_tree_report.md) | [計画](dissent_tree_protocol.md) · [結果](evidence/dissent_tree.json) |
| [#178](https://github.com/TheIllusionOfLife/open_world_discovery/pull/178) | [証言が外れたときにだけ同じ場所を再検査できるか](dissent_retest_report.md) | [計画](dissent_retest_protocol.md) · [結果](evidence/dissent_retest.json) · [応答](evidence/dissent_retest.jsonl) |
| [#179](https://github.com/TheIllusionOfLife/open_world_discovery/pull/179) | [数値を行動の隣に書けば分岐は回復するか](dissent_layout_report.md) | [計画](dissent_layout_protocol.md) · [結果](evidence/dissent_layout.json) · [応答](evidence/dissent_layout.jsonl) |
| [#180](https://github.com/TheIllusionOfLife/open_world_discovery/pull/180) | [表示された期待損失が逆だったら、有料校正をいつ買うか](dissent_meter_report.md) | [計画](dissent_meter_protocol.md) · [結果](evidence/dissent_meter.json) · [応答](evidence/dissent_meter.jsonl) |
| [#181](https://github.com/TheIllusionOfLife/open_world_discovery/pull/181) | [誤りの指摘から2回だけ検査するとき、どこまで訂正を広げられるか](dissent_patch_report.md) | [計画](dissent_patch_protocol.md) · [結果](evidence/dissent_patch.json) |
| [#182](https://github.com/TheIllusionOfLife/open_world_discovery/pull/182) | [通報地点を測らず周囲を調べる手順を自ら設計できるか](dissent_neighbors_report.md) | [計画](dissent_neighbors_protocol.md) · [結果](evidence/dissent_neighbors.json) · [応答](evidence/dissent_neighbors.jsonl) |
| [#183](https://github.com/TheIllusionOfLife/open_world_discovery/pull/183) | [具体的な助言を相対操作で保存すると、配置を変えても実行できるか](dissent_recipe_report.md) | [計画](dissent_recipe_protocol.md) · [結果](evidence/dissent_recipe.json) · [応答](evidence/dissent_recipe.jsonl) |
| [#184](https://github.com/TheIllusionOfLife/open_world_discovery/pull/184) | [装置の一部だけ配線が変わったら、どこまで記憶を書き換えるべきか](dissent_fleet_report.md) | [計画](dissent_fleet_protocol.md) · [結果](evidence/dissent_fleet.json) |
| [#185](https://github.com/TheIllusionOfLife/open_world_discovery/pull/185) | [変更範囲を知るために、どの2台を点検すべきか](dissent_scout_report.md) | [計画](dissent_scout_protocol.md) · [結果](evidence/dissent_scout.json) · [応答](evidence/dissent_scout.jsonl) |
| [#186](https://github.com/TheIllusionOfLife/open_world_discovery/pull/186) | [実際に壊した装置の記録は検査計画の改善に役立つか](dissent_incident_report.md) | [計画](dissent_incident_protocol.md) · [結果](evidence/dissent_incident.json) · [応答](evidence/dissent_incident.jsonl) |
| [#187](https://github.com/TheIllusionOfLife/open_world_discovery/pull/187) | [5属性の新しい装置でもGemma自身の引き継ぎは有効か](dissent_handoff_report.md) | [計画](dissent_handoff_protocol.md) · [結果](evidence/dissent_handoff.json) · [応答](evidence/dissent_handoff.jsonl) |
| [#188](https://github.com/TheIllusionOfLife/open_world_discovery/pull/188) | [3台目を追加検査するなら、多数決が割れる場所と修理先が変わる場所のどちらを選ぶか](dissent_third_report.md) | [計画](dissent_third_protocol.md) · [結果](evidence/dissent_third.json) |
| [#189](https://github.com/TheIllusionOfLife/open_world_discovery/pull/189) | [実測の近傍予測が割れる場所を測る手順と、その引き継ぎを作る](dissent_ballot_report.md) | [計画](dissent_ballot_protocol.md) · [結果](evidence/dissent_ballot.json) · [応答](evidence/dissent_ballot.jsonl) |
| [#190](https://github.com/TheIllusionOfLife/open_world_discovery/pull/190) | [助言を外した後、手順と文章メモは風洞・船型で役立つか](dissent_crossing_report.md) | [計画](dissent_crossing_protocol.md) · [結果](evidence/dissent_crossing.json) · [応答](evidence/dissent_crossing.jsonl) |
