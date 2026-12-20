# 測定式を自分で作り、反例を受けて改良できたか

[Issue #80](https://github.com/TheIllusionOfLife/open_world_discovery/issues/80) · [前回の総括](dissent_review_ja.md) · [当初の研究計画](forge_plan.md) · [固定した式](evidence/forge_freeze.json) · [最終検証](forge_transfer_report.md)

外からの異論を手掛かりに、何を測れば予測が良くなるかを学び、対話を終えた後の新しい分野にも持ち越せるかを調べた。前回は用意した3方策から選ぶと無助言でも同じ選択になった。そこで今回は、候補に点を付ける式をGemmaが書き、実行と採点をプログラムが担当した。

**正しい反例で直した式は、逆の情報を渡した式より良かった。それでも両分野で初案より悪く、助言による上達は確認できなかった。** 8系列のうち6系列で式が変わらず、残り2系列の改訂も互いに同じだった。次に優先する課題は、過去の判断と実質的に異なる仮説を複数作り、既存の成功も守れる検証方法を用意することだ。

## 1. 最終判定

[第19件](forge_freeze_protocol.md) で比較対象と判定を固定した。初回の無助言の式8本と、それぞれに対応する改訂版などを、開発に使っていない2分野で実行した。現場の助言や得点を最終評価中に追加する機会はない。具体的な式は [記録の policies 欄](evidence/forge_freeze.json) にある。

- UCIの[建物](https://doi.org/10.24432/C51307)は暖房負荷のシミュレーション。[発電所](https://doi.org/10.24432/C5002N)は1施設の出力記録。出典、加工、分割は[最終計画](forge_transfer_protocol.md)に記載した。
- 各分野6群、各群32抽出。12件の測定済みデータに対し、3件ずつの候補3組から一つを選ぶ。予測対象の特徴量は既知。測定先を選ぶ式にその正解は見せない。
- 表は3近傍回帰の平均絶対誤差を各抽出の追加前100に対する比に直して平均した。小さい方が良い。最大点が同じ場合は該当する組の誤差を平均した。

| 方法 | 建物 | 発電所 |
|---|---:|---:|
| 追加先を無作為に選ぶ | 94.38 | 94.01 |
| 初案の変数を入れ替える | 94.32 | 93.70 |
| Gemmaの初案 | 92.49 | 92.85 |
| **正しい反例で改訂** | **92.61** | **93.12** |
| 結果を逆にした反例で改訂 | 93.65 | 93.74 |
| 練習誤差で4回改訂した採択版 | 92.50 | 92.96 |
| 1文字変更を列挙し、練習と反例の両方で改善を要求 | 90.21 | 92.50 |
| 距離短縮だけを使う固定式 | 90.04 | 92.21 |
| 12項と無変更から開発成績で機械選択 | 89.95 | 92.16 |
| 全ての正解を後で見て選んだ参考値 | 84.57 | 88.06 |

主判定は正しい反例の改訂が初案、逆情報、距離短縮、変数置換の全てに両分野で0.5ポイント以上勝つことだった。初案と距離短縮に負けた。距離短縮に対する12項の機械選択の利得も0.10未満で、実用的な優位とは言いにくい。

### 同点の内訳

式の入力は既知点からの距離 D、対象と最寄り測定点の距離の短縮 C、近傍ラベルのばらつき S、近傍の入れ替わる対象の割合 T。指標は候補間の最大値で割る。変化した式は `D*T+S*C` に `-D*C` を加えた1種類だけだった。

| 初案との比較 | 改善 | 悪化 | 同点 | 平均改善量 | 平均悪化量 |
|---|---:|---:|---:|---:|---:|
| 建物 | 48 | 60 | 1,428 | 0.336 | 0.461 |
| 発電所 | 46 | 80 | 1,410 | 0.204 | 0.478 |

改善量は改善した分だけを足して全比較数で割り、悪化量も同様に求めた。全3,072比較中2,838が同点。8系列は同じ抽出を共有し、変化した2系列も重複するので、3,072回の独立実験とは扱えない。1群ずつ除いても改訂版は初案より建物0.10〜0.17、発電所0.20〜0.33ポイント悪かった。近傍数を1と5に変えても初案より悪い。

## 2. どこで改善が止まったか

### 何通りの案を試したか

[第1件](forge_author_report.md) ではCodexが利用者、異常調査員、保守員を演じ、無助言を含め32回答中30本が実行できた。[第2件](forge_shuffle_report.md) で各役割の8本を実際に選んだ測定先で分類すると4〜6種類。変数をランダムに入れ替えた場合は平均6.09〜7.59種類になった。練習成績で選んだ後も元の提案が置換案に勝つ役割はなかった。

[第4件](forge_plateau_report.md) で練習誤差を伝えて4回改訂した。8系列の全てで最後の2回の練習改善が合計0.1未満になった。平均練習誤差は96.864から96.828へ下がり、別群での誤差は97.018から97.085へ上がった。これは短い反復での停滞であり、モデルの能力の上限は測っていない。

### 反例を見せるだけで直るか

[第3件](forge_witness_report.md) の反例は8案に対して2種類に集中し、正しい記録を渡してもその失敗を直せたのは0件。[第5件](forge_room_report.md) で停滞版の1文字変更を列挙すると、225候補のうち11件は最大の失敗、練習全体、別群を同時に改善した。手近な変更でも改善余地は残っていた。別群の成績を使って選ぶことは実運用ではできない。

[第6件](forge_patch_report.md) では同じ変更に対し、明確に改善する事例を提示すると8件全てで採用し、悪化する事例なら8件全てで棄却した。[第18件](forge_bias_report.md) で分野を交代しながら、失敗例だけを直す変更を選ぶと平均の利得0.082に対して退行0.239。全体で選ぶと利得0.062、退行0.100だった。見せる事例により判断が変わるため、反例を選ぶ側が結果を左右する。

## 3. 法則を発見する力と、教わった法則を使う力

- [第9件](forge_omit_report.md) の模擬環境では、使う変数名と仕組みを両方伝えると8/8で真の大小関係を完全再現した。変数名だけで2/8、説明だけで1/8。正確に翻訳できる条件がある。
- [第10件](forge_experiment_report.md) では自作の4測定から式を発見できたのは0/8。外部で全1,820計画を調べて8法則を区別できる測定点を与えても0/8だった。実験者が仮説集合を持っているだけでは、Gemmaが同じ候補を自ら列挙できるとは限らない。
- [第11件](forge_scope_report.md) でその測定計画は未知の6式のうち5式を既知と誤認した。[第13件](forge_rival_report.md) で別の配線を疑うヒントを与えても対立式の発見は0/5。正しい変数の組を教えると2/5に増えた。
- [第15件](forge_switch_report.md) では英単語の一部が行動記号と重なり、無効な応答を部分的に評価する問題を発見した。元の集計を保存し、9文字の表として全15回答が無効だったことを記録した。追加の90問で、計算済み費用を各行動に付けると損失は6.853から2.161に下がった。機械で選ぶだけでも2.152であり、その差をモデル自身の学習には帰せない。

## 4. 次に進む条件

1. **異なる仮説を作れるかを先に確かめる。** 候補式ごとに、既存の案と異なる結果を予測する実験点を一つ提出させる。既知の観測と矛盾する候補と、式は違っても同じ選択をする候補を分ける。提案総数と有効な仮説数を両方記録する。
2. **一つの反例を直す変更に、壊してはいけない事例も添える。** 同じ入力予算で無作為な組、改善だけの組、改善と退行の組を比較する。採択前に無助言で選んだ案を保存して、得点による選抜と発案を区別する。
3. **測定式を改善する実験には距離短縮を残す。** 新しい分野で初案と距離短縮に同時に勝つまで、人物設定を増やすだけの実験は保留する。今回の2分野は今後、検証に使用済みとして扱う。

## 5. 証拠と限界

13件でローカルGemma 4 26Bを温度0・重み固定で実行し、[使用記録](evidence/forge_transfer.json) に454回答、入力48,030、出力3,461トークンを照合した。残る7件は計算による比較。回答数には形式違反と追加検証を含む。人間役の発言、候補の指標、許容する演算、検証器はCodexが用意した。独立した人間との長期交流、モデルの再学習、新しい科学法則の発見を示すものではない。得られた数値はこの標本、式の制約、出力長と評価方法に依存する。

## 20件のレビュー順

まず [第3件](forge_witness_report.md) と [第20件](forge_transfer_report.md) を対にして、改訂の中身と移植後の成績を確認できる。役割の影響は第6件、発見と翻訳の差は第9・10件、選抜効果は第16〜19件に詳しい。

| PR | 研究報告 | 資料 |
|---|---|---|
| [#191](https://github.com/TheIllusionOfLife/open_world_discovery/pull/191) | [測定する場所に点を付ける式をGemmaが書けるか](forge_author_report.md) | [計画](forge_author_protocol.md) · [結果](evidence/forge_author.json) · [応答](evidence/forge_author.jsonl) |
| [#192](https://github.com/TheIllusionOfLife/open_world_discovery/pull/192) | [式の形と提案数を揃えたら、Gemmaが変数を選ぶ利点はあるか](forge_shuffle_report.md) | [計画](forge_shuffle_protocol.md) · [結果](evidence/forge_shuffle.json) |
| [#193](https://github.com/TheIllusionOfLife/open_world_discovery/pull/193) | [自分の式が外した具体例を見れば重みを修正できるか](forge_witness_report.md) | [計画](forge_witness_protocol.md) · [結果](evidence/forge_witness.json) · [応答](evidence/forge_witness.jsonl) |
| [#194](https://github.com/TheIllusionOfLife/open_world_discovery/pull/194) | [自作の式を得点だけで改良し続けるとどこで止まるか](forge_plateau_report.md) | [計画](forge_plateau_protocol.md) · [結果](evidence/forge_plateau.json) · [応答](evidence/forge_plateau.jsonl) |
| [#195](https://github.com/TheIllusionOfLife/open_world_discovery/pull/195) | [停滞した式に改善余地はあるか。失敗を直す変更と採用される変更を数える](forge_room_report.md) | [計画](forge_room_protocol.md) · [結果](evidence/forge_room.json) |
| [#196](https://github.com/TheIllusionOfLife/open_world_discovery/pull/196) | [具体的な修正提案を選別できるか。正しい反例と誤った理由を組み合わせる](forge_patch_report.md) | [計画](forge_patch_protocol.md) · [結果](evidence/forge_patch.json) · [応答](evidence/forge_patch.jsonl) |
| [#197](https://github.com/TheIllusionOfLife/open_world_discovery/pull/197) | [採否を判断するために読む記録は、何件をどう選ぶべきか](forge_panel_report.md) | [計画](forge_panel_protocol.md) · [結果](evidence/forge_panel.json) |
| [#198](https://github.com/TheIllusionOfLife/open_world_discovery/pull/198) | [測定価値の決まり方が既知なら、現場の異論を式にできるか](forge_bench_report.md) | [計画](forge_bench_protocol.md) · [結果](evidence/forge_bench.json) · [応答](evidence/forge_bench.jsonl) |
| [#199](https://github.com/TheIllusionOfLife/open_world_discovery/pull/199) | [不要な変数を捨てる許可と、使う変数の指定を分離する](forge_omit_report.md) | [計画](forge_omit_protocol.md) · [結果](evidence/forge_omit.json) · [応答](evidence/forge_omit.jsonl) |
| [#200](https://github.com/TheIllusionOfLife/open_world_discovery/pull/200) | [4回の実験を自ら設計し、説明を受けずに関係を発見できるか](forge_experiment_report.md) | [計画](forge_experiment_protocol.md) · [結果](evidence/forge_experiment.json) · [応答](evidence/forge_experiment.jsonl) |
| [#201](https://github.com/TheIllusionOfLife/open_world_discovery/pull/201) | [候補を絞る検査は、想定外の法則と読み違いにも耐えるか](forge_scope_report.md) | [計画](forge_scope_protocol.md) · [結果](evidence/forge_scope.json) |
| [#202](https://github.com/TheIllusionOfLife/open_world_discovery/pull/202) | [一意に見える答えを疑ったとき、5回目の検査で未知を見抜けるか](forge_challenge_report.md) | [計画](forge_challenge_protocol.md) · [結果](evidence/forge_challenge.json) · [応答](evidence/forge_challenge.jsonl) |
| [#203](https://github.com/TheIllusionOfLife/open_world_discovery/pull/203) | [既知の式で説明できる観測に対し、別の法則を自分で提案して検証できるか](forge_rival_report.md) | [計画](forge_rival_protocol.md) · [結果](evidence/forge_rival.json) · [応答](evidence/forge_rival.jsonl) |
| [#204](https://github.com/TheIllusionOfLife/open_world_discovery/pull/204) | [提案の矛盾を返すと、検証可能な対立仮説に直せるか](forge_repair_report.md) | [計画](forge_repair_protocol.md) · [結果](evidence/forge_repair.json) · [応答](evidence/forge_repair.jsonl) |
| [#205](https://github.com/TheIllusionOfLife/open_world_discovery/pull/205) | [二つの式を保持するとき、どの現場だけ追加検証を買うべきか](forge_switch_report.md) | [計画](forge_switch_protocol.md) · [結果](evidence/forge_switch.json) · [応答](evidence/forge_switch.jsonl) |
| [#206](https://github.com/TheIllusionOfLife/open_world_discovery/pull/206) | [停滞後の修正は、まだ見ていない第4群にも残るか](forge_delayed_report.md) | [計画](forge_delayed_protocol.md) · [結果](evidence/forge_delayed.json) |
| [#207](https://github.com/TheIllusionOfLife/open_world_discovery/pull/207) | [距離短縮から一歩だけ変える式をGemmaが設計できるか](forge_offset_report.md) | [計画](forge_offset_protocol.md) · [結果](evidence/forge_offset.json) · [応答](evidence/forge_offset.jsonl) |
| [#208](https://github.com/TheIllusionOfLife/open_world_discovery/pull/208) | [失敗例だけに合わせた修正は、別分野で昔の成功を壊すか](forge_bias_report.md) | [計画](forge_bias_protocol.md) · [結果](evidence/forge_bias.json) |
| [#209](https://github.com/TheIllusionOfLife/open_world_discovery/pull/209) | [改善と退行の両方を示す少数の監査で、どの修正を残せるか](forge_freeze_report.md) | [計画](forge_freeze_protocol.md) · [結果](evidence/forge_freeze.json) · [応答](evidence/forge_freeze.jsonl) |
| [#210](https://github.com/TheIllusionOfLife/open_world_discovery/pull/210) | [反例で改訂した測定式を、新しい2分野に持ち出すと改善は残るか](forge_transfer_report.md) | [計画](forge_transfer_protocol.md) · [結果](evidence/forge_transfer.json) |
