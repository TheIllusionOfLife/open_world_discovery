# 停滞した探索を動かす入力と、残る学び

**役柄の交替を繰り返す主仮説と、教訓の分野間転移は、いずれも事前基準を満たさなかった。** ただし、過去の式を一度見えなくし、見落とした誤差の形に注意を向けると、船型では探索が動いた。その改善を簡単な計算でも再現できたことが、今回の研究の次の出発点になる。

[前回の10実験](shake_review_ja.md) · [今回の事前計画](pulse_plan.md) · [保留群の判定](evidence/pulse_holdout.json) · [感度分析](evidence/pulse_influence.json) · [生ログ監査](evidence/pulse_audit.json)

## 何を測ったか

研究の目標は、行き詰まったAIが異なる見方を取り込み、その後も自力で新しい問題を解けるようになること。今回は[風洞の騒音と船型の抵抗](pulse_domains_protocol.md)を予測する線形回帰に追加する式を1本探した。発案役と反証役が同じGemma 4 26Bで交互に提案する。実験では入力と参照できる履歴を変え、重みは固定した。各話者の文章はCodexが創作した。実在する人の反応や独立したコミュニティの効果は測っていない。

各分野4分割で開発時の誤差だけを使って採択。保留は風洞21測定群、船型4船型で分野内で共通。8履歴のうち6履歴が第4手までの最後の2手で0.5ポイント未満しか改善しなかった。以下は各履歴の線形回帰の保留RMSEを100とした値。表の値は低いほど良い。各分野を等しく重み付けした。

## 1. もう一度違う人の声を入れたら伸びるか

|8手終了時|風洞|船型|全体|
|---|---:|---:|---:|
|無刺激|100.23|94.61|97.42|
|5手目だけ問いを渡す|100.48|88.05|94.26|
|7手目に同文を再送|100.53|88.06|94.30|
|7手目に別の話者に交替|101.02|88.05|94.54|
|無関係な雑談2回|100.05|94.51|97.28|
|単純な8候補の計算（探索的）|98.99|45.38|72.18|

写真編集者、時計修理職人、リレー競技の運営者、窓口係が語る[比喩](pulse_novelty.py)を事前に固定。交替の目標は無刺激・1回の双方を平均1ポイント以上上回り、各分野でも改善することだった。交替は1回に0.27ポイント負けた。無刺激からの改善は全体で2.88ポイントだが、事前に停滞した6履歴では0.41ポイント悪化。非停滞の船型の履歴4だけを外しても、全体で0.45ポイント悪化する。開発時に増えた予測の種類は交替27、1回24、同文22。この多様性と成績は連動しなかった。

## 2. 問題を読んだ人の指摘ならどうか

ここからは開発結果を見た後の探索。無刺激8手を共通の出発点とし、9手目の改善を測った。**この表は正が改善**。式を隠す場合でも得点、残差の概要、採択基準は維持した。

|9手目に渡すもの|風洞|船型|全体|
|---|---:|---:|---:|
|式を表示、本人宛ての手紙|0.00|−0.00052|−0.00026|
|式を隠すだけ|0.00|+0.04|+0.02|
|式を隠し他人宛ての手紙|+1.70|0.00|+0.85|
|式を隠し本人宛ての手紙|−0.95|+33.25|+16.15|
|式を隠し全員に残差の読み方を教える|0.00|+49.23|+24.62|
|さらに家庭教師と名乗る|0.00|+27.34|+13.67|
|残差の曲がりが最大の列の二乗を機械的に試す|+0.94|+49.23|+25.09|

陶芸家の手紙は、特定の変数の中央にくぼみが残ることを指摘し、その変数だけで鉢の形を作るよう勧めた。大きなヒントをCodexが与えている。式を見せたままだと過去の式を継ぎ足すことも多く、8案中4案が無効。式を伏せると7案が有効で、船型3履歴が大きく伸びた。文字数の減少や48トークンの出力上限の影響もある。10手目に履歴を戻し助言を消すと、この条件でさらに改善した履歴はゼロだった。

全員に同じ「各列を低中高の3区間に分けた残差を読み、最も向きが変わる1列を曲げよう」という操作を伝えると、船型の全4履歴で機械的な二乗と同じ成績だった。どの保留船型を外しても差はゼロ。新しい視点の中身と、それを誰が供給したかを分けて考える必要がある。

## 3. Gemmaだけで次の問題に持ち越せるか

10手の記録を見せ、元の式や変数名を含まない英語24語以内の教訓を書かせた。反対の分野の新しい探索で初手だけに渡し、さらに2手進めた。メモなし、無刺激由来の両方を各分野で上回ることが目標だった。

|転移先の3手後|風洞|船型|全体|
|---|---:|---:|---:|
|メモなし|100.69|94.61|97.65|
|無刺激由来|100.69|93.31|97.00|
|交替由来|97.06|99.99|98.52|
|式を隠し手紙を渡した経験由来|99.28|98.87|99.08|
|Codexの共通助言を直接渡す（探索的）|101.21|59.05|80.13|

交替の教訓は船型から風洞へ移すと改善し、逆方向では悪化した。測定群を1つずつ除いても方向は変わらない。教訓の生成24件は全て形式を満たしたが、1列への簡素化が成功した直後に複雑化を勧めた例もある。この2課題では、役に立った操作を自力で抽出して持ち出せるという証拠が足りない。

## 次に確かめたいこと

1. 同じ入力長・出力上限で、過去の式の表示、式の代わりに失敗の種類だけを表示、過去の式を隠す条件を比べる。単に長い式の模倣が減った可能性を調べる。
2. Codexには変数名や曲げ方を指定させず、予測が外れた事例だけを提示する。Gemmaが自分で注目する変数と操作を選べるか、単純な候補列挙を上回るかを測る。
3. 教訓を書かせる前に、どの操作が改善の原因かを1つずつ取り除いて確かめさせる。今回の保留群はすでに使用済みなので、新しい分野で単一変数の二乗が効かない課題も用意する。

## 再現とレビュー順

ローカル推論480回の内訳は提案456回、教訓生成24回。入力223,930、出力10,923トークン。Codexの作業量は含まない。同じ出発点は再利用し、条件ごとの費用は等しくない。38条件×8履歴の採択式と保留成績を検算した。監査は同じデータと評価器を使った再構成であり、追試には新しい推論とデータが要る。分野内の履歴は測定群を共有しており、独立標本としての有意性は主張しない。

各PRは直前のPRを土台とする。最終ブランチで `uv run python -m unittest`、各報告記載のコマンドで保存ログを再生できる。[CI](.github/workflows/ci.yml)も20件を再生する。まず #128 と #129、続いて #121 と #127 で改善の中身を確認できる。

|PR|実験と次の判断|資料|
|---|---|---|
| [#111](https://github.com/TheIllusionOfLife/open_world_discovery/pull/111) | [前回の提案は予測まで異なっていたか](pulse_novelty_report.md) | [計画](pulse_novelty_protocol.md) · [結果](evidence/pulse_novelty.json) |
| [#112](https://github.com/TheIllusionOfLife/open_world_discovery/pull/112) | [風洞と船型の測定群を隔離し、変数名を伏せる](pulse_domains_report.md) | [計画](pulse_domains_protocol.md) · [結果](evidence/pulse_domains.json) |
| [#113](https://github.com/TheIllusionOfLife/open_world_discovery/pull/113) | [最初の4手で何が止まるかを測る](pulse_onset_report.md) | [計画](pulse_onset_protocol.md) · [結果](evidence/pulse_onset.json) |
| [#114](https://github.com/TheIllusionOfLife/open_world_discovery/pull/114) | [刺激なしで4手延長したときの自然回復を測る](pulse_closed_report.md) | [計画](pulse_closed_protocol.md) · [結果](evidence/pulse_closed.json) |
| [#115](https://github.com/TheIllusionOfLife/open_world_discovery/pull/115) | [1回の問いが直後と後続の探索に与える効果を分ける](pulse_once_report.md) | [計画](pulse_once_protocol.md) · [結果](evidence/pulse_once.json) |
| [#116](https://github.com/TheIllusionOfLife/open_world_discovery/pull/116) | [同じ問いを2度渡す効果を同一履歴で比べる](pulse_repeat_report.md) | [計画](pulse_repeat_protocol.md) · [結果](evidence/pulse_repeat.json) |
| [#117](https://github.com/TheIllusionOfLife/open_world_discovery/pull/117) | [2回目の話者を変えると同じ問いの反復を上回るか](pulse_rotate_report.md) | [計画](pulse_rotate_protocol.md) · [結果](evidence/pulse_rotate.json) |
| [#118](https://github.com/TheIllusionOfLife/open_world_discovery/pull/118) | [停滞を検出したときだけ早く介入する価値を測る](pulse_timing_report.md) | [計画](pulse_timing_protocol.md) · [結果](evidence/pulse_timing.json) |
| [#119](https://github.com/TheIllusionOfLife/open_world_discovery/pull/119) | [2回の無関係な雑談を同じ受け手に渡す](pulse_chatter_report.md) | [計画](pulse_chatter_protocol.md) · [結果](evidence/pulse_chatter.json) |
| [#120](https://github.com/TheIllusionOfLife/open_world_discovery/pull/120) | [本人の誤差を読んだ8人の架空の読者に反論させる](pulse_readers_report.md) | [計画](pulse_readers_protocol.md) · [結果](evidence/pulse_readers.json) |
| [#121](https://github.com/TheIllusionOfLife/open_world_discovery/pull/121) | [過去の式を伏せると新しい視点を試せるか](pulse_mask_report.md) | [計画](pulse_mask_protocol.md) · [結果](evidence/pulse_mask.json) |
| [#122](https://github.com/TheIllusionOfLife/open_world_discovery/pull/122) | [式を隠すだけの対照と、刺激終了後の純増を測る](pulse_after_report.md) | [計画](pulse_after_protocol.md) · [結果](evidence/pulse_after.json) |
| [#123](https://github.com/TheIllusionOfLife/open_world_discovery/pull/123) | [Gemma自身が問題固有の記号を外した教訓を書けるか](pulse_lessons_report.md) | [計画](pulse_lessons_protocol.md) · [結果](evidence/pulse_lessons.json) |
| [#124](https://github.com/TheIllusionOfLife/open_world_discovery/pull/124) | [他分野への短い教訓だけで最初の仮説は良くなるか](pulse_cross_report.md) | [計画](pulse_cross_protocol.md) · [結果](evidence/pulse_cross.json) |
| [#125](https://github.com/TheIllusionOfLife/open_world_discovery/pull/125) | [教訓の送り手をずらし、共通の助言とも比較する](pulse_swap_report.md) | [計画](pulse_swap_protocol.md) · [結果](evidence/pulse_swap.json) |
| [#126](https://github.com/TheIllusionOfLife/open_world_discovery/pull/126) | [転移先でメモを消した後の追加改善を分ける](pulse_withdraw_report.md) | [計画](pulse_withdraw_protocol.md) · [結果](evidence/pulse_withdraw.json) |
| [#127](https://github.com/TheIllusionOfLife/open_world_discovery/pull/127) | [家庭教師の肩書き・具体的な助言・単純な計算を分ける](pulse_rule_report.md) | [計画](pulse_rule_protocol.md) · [結果](evidence/pulse_rule.json) |
| [#128](https://github.com/TheIllusionOfLife/open_world_discovery/pull/128) | [共通の保留群で反復の主仮説と転移を判定する](pulse_holdout_report.md) | [計画](pulse_holdout_protocol.md) · [結果](evidence/pulse_holdout.json) |
| [#129](https://github.com/TheIllusionOfLife/open_world_discovery/pull/129) | [履歴と測定群を別々に除いて結論の感度を測る](pulse_influence_report.md) | [計画](pulse_influence_protocol.md) · [結果](evidence/pulse_influence.json) |
| [#130](https://github.com/TheIllusionOfLife/open_world_discovery/pull/130) | [生ログから採択を再構成し、助言の出所と研究結果を総括する](pulse_audit_report.md) | [計画](pulse_audit_protocol.md) · [結果](evidence/pulse_audit.json) |
