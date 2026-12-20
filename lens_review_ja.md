# 失敗例から何を学べたか

[前回の20件](pulse_review_ja.md) · [当初の計画](lens_plan.md) · [保留結果](evidence/lens_holdout.json) · [感度と費用](evidence/lens_audit.json)

研究の目標は、行き詰まったAIが外から来た観測を使って考えを改め、次の問題でも自力で改善すること。今回はCodexが装置の担当者、整備担当者、品質検査員、製品テスターを演じた。数値は実験の開発データから取り出し、声のかけ方と事例の選び方を変えた。

**誤差が大きい順に事例を渡す方法と、成功した式の一部を取り除いて教訓を書かせる方法はいずれも事前基準を満たさなかった。** 一方、比較する組を明示する方法は合成課題で有望だった。現実の観測では似た事例を選んでも同じ効果は出ず、追加情報を取り去った後の成長も確認できていない。

## 判定方法

- 同じGemma 4 26Bが発案と批評を交替し、4列の線形回帰に加える式を一度に1本提案。係数は学習で推定し、開発RMSEが下がったときだけ従来の式と置換。開発での採択を固定してから第19件で保留群を採点した。
- 誤差は課題ごとに線形回帰のRMSEを100とした値。低いほど良い。改善幅は対照からの減少で、正なら改善。課題を同じ重みで集計した。
- 合成は積、差の絶対値、1列の折れ曲がり、比の各3件。出発点12件と、関係する列と乱数を変えた転移先12件。開発は全組合せ81行、保留は連続分布240行ずつ。両主比較とも、指定した2対照の双方に平均2ポイント以上、かつ4種類中3種類以上で改善することを事前条件とした。

## 1. 何を隠すか

前回の風洞・船型の記録に同じ個別の手紙を付けて追試した。出力上限を48から96トークンに増やすと有効式は4件から6件に増えたが、採択結果は変わらなかった。表示と非表示の両方に埋め草を足して8組の入力トークン数を揃えても、開発時の追加改善は過去式を見せると0.005、隠すと17.837ポイント。残差と得点はどちらも見えている。これは既知のデータでの診断で、埋め草そのものの影響と、手紙が有効な列を指定していた影響は残る。

## 2. 何を見せるか

合成12件の4手目の保留誤差は92.73。開発の最後の2手で0.5ポイント未満しか改善しなかった9件を停滞とした。第5手は以下の通り。

|条件|保留誤差|4手目からの改善|
|---|---:|---:|
|過去式を表示し続ける|91.78|+0.96|
|過去式を隠し、追加例なし|91.47|+1.27|
|誤差上位4例|92.23|+0.51|
|無作為4例（事前の対照）|78.95|+13.79|
|無作為4例（別の抽出2回）|91.99 / 92.65|+0.75 / +0.09|
|1列だけ変えた2組を提示|83.65|+9.08|
|同じ2組に整備担当者の問いを付ける|75.93|+16.80|
|2列を変えた四隅を提示|80.80|+11.94|
|同じ四隅に品質検査員の問いを付ける|60.18|+32.55|
|四隅で変化した2列を機械的に掛ける|57.42|+35.32|

**主比較**　上位4例は追加なしに0.76、無作為に13.28ポイント負けた。最初の無作為抽出が特に良かったのは課題4と6の影響が大きく、抽出をやり直すと消えた。無作為を推奨する根拠も弱い。

**探索的な発見**　整備担当者は「1行目と2行目、3行目と4行目をそれぞれ比較して」と伝えた。同じ数値を装置担当者が示した場合より7.72ポイント良い。4種類のうちどれか1種類を除いたときも差は+2.69〜+10.29。ただし、列を1つだけ変えた組を作れる格子と、残差の変化が大きい組を選ぶ手続きが必要だった。話者と指示は同時に変えている。

品質検査員は「前半の変化と後半の変化は同じか」と聞いた。この上積みは積の課題を除くとゼロになる。比較表は残差の差の差が最大になる2列をプログラムが選んでいた。選ばれた列を掛けるだけで12件中11件は検査員と同点、残る1件も計算が勝った。観測の選び方に多くの解法が含まれていた。

第6・7手で報告を消して過去式を戻した後の追加改善は、検査員0.00、整備担当者0.72。最初に得たよい式を保持できても、継続的な改善は小さい。

## 3. 次の問題で自力で使えたか

検査員の7手を基に、採択式の演算を1か所ずつ外した42候補を追加評価した。最良の簡略化と得点をGemmaに見せる条件を設けた。別の問題には元の式や手紙を渡さず、Gemmaが書いた24語以内の教訓だけを渡した。

|転移先の初手|保留誤差|
|---|---:|
|メモなし|91.11|
|無報告履歴の教訓|86.98|
|検査員の履歴から書いた教訓|92.26|
|同じ履歴＋除去検査の教訓|90.61|
|除去検査あり、異なる仕組みからの教訓|88.34|

**主比較**　除去検査で検査なしから1.65ポイント、メモなしから0.50ポイント改善した。後者は1課題を外すと−0.14〜+1.25。組み合わせを変えた方が良い場合もあり、有用な操作を特定し別の問題で使えたとは結論できない。短文に書き直すと、有効だった積が単に「単純な組み合わせを試す」に変わった例もある。

## 4. 新しい観測データでの確認

[燃費392行・赤ワイン品質1,599行](lens_world_protocol.md)の各4列を使った。保留は燃費78群78行、品質271群317行。同じ分野内の4分割はこの保留群を共有する。品質評価は順序を持つ得点で、ここでは数値として近似した。

|初手|燃費|品質|平均|
|---|---:|---:|---:|
|メモなし|104.90|98.47|101.68|
|除去検査ありの教訓|104.20|99.38|101.79|
|類似製品2組とテスターの問い|113.85|98.86|106.35|
|2列の積6候補を開発で選ぶ|113.68|98.08|105.88|

テスターの問いは開発で平均誤差を96.40から94.02に改善したが、保留では4.67ポイント悪化した。燃費では1群ずつ除いても悪化幅は6.58〜9.81。実測の比較では他の3列も少し変化し、取り上げた列以外の違いもある。合成のように差を1列に帰せるとは限らない。このデータで改善を保証できる介入は見つからなかった。

## 次の判断

次は**比較する観測をGemma自身が選べるか**を優先する。今回の四隅の列選びは、プログラムが全候補の残差を先に読めた。次の試験では観測を開ける前に、どの条件を変えるか、どんな結果なら今の仮説を捨てるかをGemmaに宣言させる。同じ測定回数の無作為選択・固定計画と比べる。比較対象の選定、解釈、後日の再利用に分けて、どの段階で助けが必要かを測る。今回の保留データは再選抜に使用しない。

## 費用、再現、レビュー順

モデルの重みは固定。ローカル推論500回、入力184,302、出力5,916トークン。Codexによる設計、候補の計算、追加の開発データ参照はこれに含まない。生ログから採択式と保留得点456件を再構成した。同じ履歴を共有する条件を含み、456回の独立追試ではない。独立した人間からの応答は使用していない。

最終ブランチで `uv run python -m unittest` と各報告の再生コマンドを実行できる。[CI](.github/workflows/ci.yml)にも全20件の再生を追加した。結論は #149 と #150、比較の設計は #140・#141・#148、転移の検証は #143〜#147 にある。各PRは番号順に並び、2件目以降は直前のPRとの差分を表示する。

|PR|実験報告と次の判断|資料|
|---|---|---|
| [#131](https://github.com/TheIllusionOfLife/open_world_discovery/pull/131) | [打ち切りを緩めると過去の式を引きずる失敗が消えるか](lens_limit_report.md) | [計画](lens_limit_protocol.md) · [結果](evidence/lens_limit.json) |
| [#132](https://github.com/TheIllusionOfLife/open_world_discovery/pull/132) | [同じ入力長でも過去の式を伏せると改善するか](lens_length_report.md) | [計画](lens_length_protocol.md) · [結果](evidence/lens_length.json) |
| [#133](https://github.com/TheIllusionOfLife/open_world_discovery/pull/133) | [過去の試行を失敗の種類だけで伝えるとどうか](lens_trace_report.md) | [計画](lens_trace_protocol.md) · [結果](evidence/lens_trace.json) |
| [#134](https://github.com/TheIllusionOfLife/open_world_discovery/pull/134) | [仕組みと配置を変えた合成24課題と実測2分野を固定する](lens_world_report.md) | [計画](lens_world_protocol.md) · [結果](evidence/lens_world.json) |
| [#135](https://github.com/TheIllusionOfLife/open_world_discovery/pull/135) | [合成12課題で自由な4手が止まる場所を特定する](lens_start_report.md) | [計画](lens_start_protocol.md) · [結果](evidence/lens_start.json) |
| [#136](https://github.com/TheIllusionOfLife/open_world_discovery/pull/136) | [助言を加えず過去式を隠すだけで新しい解を得られるか](lens_reset_report.md) | [計画](lens_reset_protocol.md) · [結果](evidence/lens_reset.json) |
| [#137](https://github.com/TheIllusionOfLife/open_world_discovery/pull/137) | [現場から予測が外れた4例を報告する](lens_miss_report.md) | [計画](lens_miss_protocol.md) · [結果](evidence/lens_miss.json) |
| [#138](https://github.com/TheIllusionOfLife/open_world_discovery/pull/138) | [失敗例の選択に価値があるか無作為な4例と比べる](lens_sample_report.md) | [計画](lens_sample_protocol.md) · [結果](evidence/lens_sample.json) |
| [#139](https://github.com/TheIllusionOfLife/open_world_discovery/pull/139) | [入力と誤差の対応を崩し、抽出の偶然も検査する](lens_shuffle_report.md) | [計画](lens_shuffle_protocol.md) · [結果](evidence/lens_shuffle.json) |
| [#140](https://github.com/TheIllusionOfLife/open_world_discovery/pull/140) | [整備担当者が条件を一つだけ変えた比較を持ち込む](lens_pairs_report.md) | [計画](lens_pairs_protocol.md) · [結果](evidence/lens_pairs.json) |
| [#141](https://github.com/TheIllusionOfLife/open_world_discovery/pull/141) | [品質検査員が2条件の組み合わせを変えるとどうか](lens_corners_report.md) | [計画](lens_corners_protocol.md) · [結果](evidence/lens_corners.json) |
| [#142](https://github.com/TheIllusionOfLife/open_world_discovery/pull/142) | [比較例を引き上げてから2手の自力改善を測る](lens_after_report.md) | [計画](lens_after_protocol.md) · [結果](evidence/lens_after.json) |
| [#143](https://github.com/TheIllusionOfLife/open_world_discovery/pull/143) | [採択式の演算を一つずつ取り除き効果を測る](lens_remove_report.md) | [計画](lens_remove_protocol.md) · [結果](evidence/lens_remove.json) |
| [#144](https://github.com/TheIllusionOfLife/open_world_discovery/pull/144) | [検査結果を知るとGemmaが書く教訓は変わるか](lens_lesson_report.md) | [計画](lens_lesson_protocol.md) · [結果](evidence/lens_lesson.json) |
| [#145](https://github.com/TheIllusionOfLife/open_world_discovery/pull/145) | [列の配置が変わった12課題の初手に教訓だけを渡す](lens_transfer_report.md) | [計画](lens_transfer_protocol.md) · [結果](evidence/lens_transfer.json) |
| [#146](https://github.com/TheIllusionOfLife/open_world_discovery/pull/146) | [異なる仕組みの教訓でも同じ結果になるか](lens_route_report.md) | [計画](lens_route_protocol.md) · [結果](evidence/lens_route.json) |
| [#147](https://github.com/TheIllusionOfLife/open_world_discovery/pull/147) | [合成課題の教訓と現場からの報告を燃費と品質の予測に使う](lens_field_report.md) | [計画](lens_field_protocol.md) · [結果](evidence/lens_field.json) |
| [#148](https://github.com/TheIllusionOfLife/open_world_discovery/pull/148) | [単純な積で役柄付きの改善をどこまで再現できるか](lens_direct_report.md) | [計画](lens_direct_protocol.md) · [結果](evidence/lens_direct.json) |
| [#149](https://github.com/TheIllusionOfLife/open_world_discovery/pull/149) | [未使用データで反例の選択と教訓の転移を判定する](lens_holdout_report.md) | [計画](lens_holdout_protocol.md) · [結果](evidence/lens_holdout.json) |
| [#150](https://github.com/TheIllusionOfLife/open_world_discovery/pull/150) | [成績の偏りと生ログを監査し、20件の研究判断をまとめる](lens_audit_report.md) | [計画](lens_audit_protocol.md) · [結果](evidence/lens_audit.json) |
