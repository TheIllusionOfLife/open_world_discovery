# 交流後にAIは単独で実験を改善できたか

[Issue #80](https://github.com/TheIllusionOfLife/open_world_discovery/issues/80) ・ [当初の計画](cycle_plan.md) ・ [前回の総括](frontier_review_ja.md) ・ [監査データ](evidence/cycle_audit.json)

**現方式での外部相談の拡大は打ち切る。** 他者の記録を再利用する価値は一部の条件に残った。本人宛ての追加利益、別の課題でAIが観測に合わせて行動を変える能力の向上、未知の法則を独力で発見する能力の向上は確認できなかった。

## 何を測ったか

最初に状態0または1を観測し、左右どちらか一方のセンサーを選ぶ。各状態で片方は隠れた信号と必ず一致し、もう片方は半分だけ一致する。正しい側は状態間で同じでもよい。練習後に持ち越すのは2文字だけ。例えば LR なら状態0で左、1で右を使う。会話と個別の成否を除き、全ての信号・妨害の組で予測の期待精度を測った。モデルの重みは固定した。

同じGemma 4 26Bを別の履歴で呼び出した。配線4通りを各3回、計12ブロック。各ブロックの2人は経験した状態が逆で、提供側の6試行を共有する。個人履歴は2試行。単独は8試行を使う再考と表作成、他者条件は6試行を読む助言生成と受信者の表作成。どちらも2推論で、担当ごとに見える情報と実トークン数は異なる。質問は未経験の状態についての定型文。生記録だけの条件は生成を省いた参考値。

## 何が変わったか

|渡したもの|状態ごとの正しい操作 / 48|観測前に枝を固定|表を機械実行|観測による利益|
|---|---:|---:|---:|---:|
|単独で作ったメモ|29|78.13%|80.21%|+2.08 pt|
|他者宛ての回答|34|82.29%|85.42%|+3.13 pt|
|本人宛ての回答|29|81.25%|80.21%|−1.04 pt|
|提供側の生記録|35|83.33%|86.46%|+3.13 pt|

観測前の対照では同じ表の2行から等確率で1行を先に決める。行動の周辺分布を揃えて状態との対応だけを壊す。真の状態と信号で採点する。最良の固定計画とは異なる。差は丸め前に計算した。

- **H1 記録の再利用**　再生は単独より5.21ポイント高く、12組で6勝1敗5同点。ただし増えた正解5件は全て集計上、既経験側の純増。未経験側はどちらも17/24。書き手の分担や質問が向けた注意にも左右される。
- **H2 本人宛ての効果**　提供側の同じ回答を2人の間で戻すと、再生比−5.21、単独比0ポイント。本人宛てにするため新しい情報を追加していない。自由な往復対話については分からない。
- **H3 適応の改善**　再生の5.21ポイントのうち4.17は事前固定でも残った。適応差は再生+1.04、本人宛て−3.13ポイント。両方に正の効果があるとは判断できない。

## 判断の根拠と限界

正解の手順を文章で明示する校正には合格した。ところが2文字の表を使って新しい観測を解釈する段階では、全64応答が先頭のAとなり、全条件で75%に戻った。表示順、出力候補順、文字、状態の読み替えが関係しうる。2種類の観測は同じ装置の表現違いで、独立した2種類の自然法則の発見を示す証拠にはならない。

第三者の[Zooデータ](https://doi.org/10.24432/C5R59V)でも、追加の属性を一つ測る利益はあったが、その属性を状態に応じて変える利益は小さかった。表の構成と予測課題は今回定義した。16,380組は同じ行と列を共有する。生記録から人間が定めた尤度で推定できることや、共通予測器の改良を、AI自身による発見に含めない。

**事後監査による留保**　#98 の三択を逆順にしても、分岐法は常に中央のBだった。生の依頼と回答を再照合すると、順序を変えても同じ手順を選んだ単独6件と提供側3件は全てこの位置にある。手順の意味に従ったのか、Bを選んだのかは判別できない。位置の変わらなかった選択を保留すると、両群とも初手のみになり差は消える。したがって記録から分岐法が転移した証拠には含めない。

独立に反復した単位は練習データの12ブロック。各配線3組だけの事後の再標本化は、一部で区間が一点になる。別の提供者による確認試験、長期間の交流、重みの更新は行っていない。3ポイントは拡大の判断用に置いた暫定値。今回の判断は現方式への投資に限り、社会学習一般の不成立を意味しない。

## レビュー順

各行は直前のPRがベース。各報告末尾に、結果を踏まえて次の課題を選んだ理由と再現コマンドを記した。研究判断を先に見る場合は #90、#91、#95、#97、#99 を参照。

|PR|実験と報告|主要な結果|
|---|---|---|
|[81](https://github.com/TheIllusionOfLife/open_world_discovery/pull/81)|[固定計画だけで得られる改善幅を再計算する](cycle_baselines_report.md)|上位2測定の事前選択だけで無作為より+3.08ポイント。|
|[82](https://github.com/TheIllusionOfLife/open_world_discovery/pull/82)|[固定観測の最小予算を辞書全体で調べる](cycle_identify_report.md)|追加2点の561組中98組が全辞書を識別。|
|[83](https://github.com/TheIllusionOfLife/open_world_discovery/pull/83)|[単独測定の性能差による問題選別の影響を測る](cycle_selection_report.md)|単独測定の価値差による選別を外しても470/600表で分岐利益ゼロ。|
|[84](https://github.com/TheIllusionOfLife/open_world_discovery/pull/84)|[条件付きセンサーで適応の価値を校正する](cycle_worlds_report.md)|状態計と条件付きセンサーで分岐余地は16.67、12.50ポイント。|
|[85](https://github.com/TheIllusionOfLife/open_world_discovery/pull/85)|[初手と予測器を揃え、観測が行動に及ぼす効果を分ける](cycle_intervene_report.md)|逆の観測を見せると正しい表でも50%。固定表の差はゼロ。|
|[86](https://github.com/TheIllusionOfLife/open_world_discovery/pull/86)|[Gemma 26Bは正解手順を全順序で実行できるか](cycle_execute_report.md)|20問中18問が全8順序で正解。156/160。|
|[87](https://github.com/TheIllusionOfLife/open_world_discovery/pull/87)|[自然言語の条件を実行可能な分岐表に変換できるか](cycle_compile_report.md)|条件文から表への転記は20/20。|
|[88](https://github.com/TheIllusionOfLife/open_world_discovery/pull/88)|[正解文を外し、試行履歴から単独で手順を獲得する](cycle_practice_report.md)|単独で8/24表が完全一致。|
|[89](https://github.com/TheIllusionOfLife/open_world_discovery/pull/89)|[H1 他者宛ての記録は単独探索を上回るか](cycle_replay_report.md)|他者宛ての再生は11/24表が完全一致。|
|[90](https://github.com/TheIllusionOfLife/open_world_discovery/pull/90)|[H2 回答集合を変えずに宛先だけを戻す](cycle_address_report.md)|宛先を戻すと再生に対し0勝5敗7同点。|
|[91](https://github.com/TheIllusionOfLife/open_world_discovery/pull/91)|[H3 再生による上積みを事前選択と適応に分解する](cycle_adapt_report.md)|再生の差の約8割は観測前にも残る。|
|[92](https://github.com/TheIllusionOfLife/open_world_discovery/pull/92)|[独立した練習と重複した練習の価値を全列挙する](cycle_overlap_report.md)|情報を全て統合できる理想推定器の母平均は独立8試行で96.02%。|
|[93](https://github.com/TheIllusionOfLife/open_world_discovery/pull/93)|[6試行の生記録は助言への要約より有用か](cycle_facts_report.md)|生記録で13/24表が完全一致。同じ標本の尤度推定は100%。|
|[94](https://github.com/TheIllusionOfLife/open_world_discovery/pull/94)|[誤った配線の記録を証拠から棄却できるか](cycle_reject_report.md)|全48件で拒否。反転した記録のうち検出可能な矛盾は7/24。|
|[95](https://github.com/TheIllusionOfLife/open_world_discovery/pull/95)|[凍結表だけを持ち越し、未知の2種類の観測を読み替える](cycle_transfer_report.md)|偶奇と符号で全64回がA。|
|[96](https://github.com/TheIllusionOfLife/open_world_discovery/pull/96)|[既存のZoo属性表で分岐の上限と標本外の利益を比べる](cycle_zoo_report.md)|属性の値を直接使う分岐は60.70%、無測定は71.39%。|
|[97](https://github.com/TheIllusionOfLife/open_world_discovery/pull/97)|[属性ごとの予測器を訓練し、追加測定の実益を監査する](cycle_decoder_report.md)|条件付き多数決の分岐78.45%、固定78.40%。|
|[98](https://github.com/TheIllusionOfLife/open_world_discovery/pull/98)|[元のメモから汎用の選択法を取り出し、別分割に移せるか](cycle_portability_report.md)|残り3分割で分岐と固定の差は絶対値0.1ポイント未満。|
|[99](https://github.com/TheIllusionOfLife/open_world_discovery/pull/99)|[12ブロックの不確実性と確認試験の予算を見積もる](cycle_precision_report.md)|各配線3組で一部の区間が退化。推論回数だけ増やす根拠は弱い。|
|[100](https://github.com/TheIllusionOfLife/open_world_discovery/pull/100)|[生ログから20件の判断を検算し、研究全体を総括する](cycle_audit_report.md)|9本の新規ログを集計。4条件の表と精度を再計算。|

## 資源と再現

ローカル526推論、入力と出力の合計57,161トークン。追加の外部相談0。共用した回答や表は一回だけ計上した。候補表の列挙、電力、CI、作業時間はこのトークン数に含まない。学習時の回答を含む記録は合成の実験に限定した。

Python 3.12.13で `uv run python -m unittest` を実行し、各報告のコマンドで保存結果と照合できる。CIは全ての cycle_*.py をオフライン再生する。新しい独立試行とは区別する。モデルの固定情報は relay.py と replication.py、各推論の本文と消費量は evidence/cycle_*.jsonl にある。

次に投資する候補は、出典と適用範囲を確認できる記録を、未知の課題で再利用する方式。現在の候補を選び直す実験はここで終える。再開時には、研究者が正解表を埋め込んでいない課題で、単独の強い推定器を上回る改善がどの行動から生じたかを検証する。
