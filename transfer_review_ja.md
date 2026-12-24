# 交流後に一人で検査を選べるか

[レビュー #362 と返信](https://github.com/TheIllusionOfLife/open_world_discovery/issues/362#issuecomment-8024862844) ・ [研究目標 #298](https://github.com/TheIllusionOfLife/open_world_discovery/issues/298) ・ [今回の事前計画](research/guard/stage3-matched/protocol.json)

**#320〜#364 の記録では、本人の誤りに合わせた問いが単独練習と別履歴向けの問いの再利用を上回るかは未測定。** 44本のうち25本が設計計算、19本がモデルを呼んだ試験を含む。1本に複数の対照や再試験がある。以下の件数は独立した発見数を表さない。

## 何が分かったか

| 範囲 | 観察 | 解釈の範囲 |
|---|---|---|
| #320〜#332　設計計算 | [候補を残す方法](evidence/transfer_ambiguity.json)は多数決の83.81%を88.53%に改善した。単独は94.92%。[成功した記録に偏る場合](evidence/transfer_selection.json)も単独の81.62%に届かなかった。 | 共有情報の質と取得費の双方が効く。 |
| #333〜#335　Gemma | [規則を書かせた主条件](evidence/transfer_commitment.json)は72件すべてが上限に達した。選択肢を制約した再試験は別集計。 | 無回答から規則の獲得を判定できない。 |
| #336〜#347　設計計算 | [8人が12課題ずつ使う場合](evidence/transfer_community.json)は共有80.51%、最良の固定単独76.92%。1人や1課題では逆転した。[例外が8人中2人](evidence/transfer_discord.json)で平均の利益も消えた。 | 教え手の費用を分担できる条件に限る。目印の取得費や例外側の損失にも注意が要る。 |
| #348〜#353　Gemma | [測定は1回と先に伝える](evidence/transfer_scarcity.json)と両表示順で正しい選択が3/12から11/12に増えた。[同じ記録の出所の表記](evidence/transfer_origin.json)を変えると11、12、10/12。 | 同じ課題でメモを使う試験。単独で練習する対照がない。 |
| #354〜#358　Gemma | [#356](evidence/transfer_witness.json)でメモ36件中9件が字数超過。[#358](evidence/transfer_formatting.json)で文章メモを挟んだ全順正解は10/12。 | メモ作成と実行の失敗が混ざる。 |
| #359〜#361　原試験と訂正 | [#359](research/guard/transfer-inquiry/analysis.json)の実演あり1/12、評価を隠した条件0/12は当時の見せ方に限る。[#360](research/guard/transfer-forecast/analysis.json)の最終問題は全12問が検査Uの語の置換。[#361](evidence/transfer_switchback.json)の予測48件中38件は打ち切り、メモ24件中3件は字数超過。 | 空欄時38/76、表示時16/20。表示された盤は無作為抽出ではない。特定名に固執したという解釈と、それに基づく次の仮説を撤回した。別課題の再試験は合算しない。 |
| #363・#364　実行と判断 | [#363](research/guard/transfer-atomic/analysis.json)はMuseで実行8/10のため評価を中止。[#364](research/guard/transfer-decoder/analysis.json)は本人の両順正解が交流18/24、単独23/24。機械選択は両群23/24相当。 | 機械は同点を半点とした。両順成功とは採点が違い、交流後の改善は確定しない。 |

## 収録範囲と再生

[欠測一覧](evidence/study_quality.json)はログごとに、時間切れ、生成上限、その他の異常終了、空欄、通常終了後のメモ字数超過を重複なく数える。形式違反や誤答は個々の採点結果を参照。元のGemmaの21ログは診断を含め2,192要求、上限193件、字数超過18件。#362 本文の対象に #363 の300要求が加わった。Museの再試験は別ログ。新しい推論をせずに次のコマンドで検証できる。

```sh
set -eo pipefail
for study in transfer_*.py study_quality.py stage3.py; do
  uv run python "$study" | diff - "evidence/${study%.py}.json"
done
```

モデル試験のJSONはログ別の `missing_by_log` を追加した。以前のトップレベルが配列のものは元の配列を `result` に格納し、辞書のものは既存キーを維持した。設計計算には推論の欠測を定義しない。

## 段階3の判断

[初手の再測定](evidence/transfer_forecast.json)で3群とも24/24提出を確認した。同じ入力を共有したため実際は56要求。提出率の確認に限り、正答率は進行判断に使わなかった。[実行確認の結果](evidence/stage3.json)と[判断記録](research/guard/stage3-matched/analysis.json)に続く。

### 今回の実行確認は環境障害で停止

Museへの最初の2要求はいずれも[GPUメモリ不足でHTTP 500](evidence/stage3_oom.txt)となり、採点できる回答は0件だった。別の大型モデルも同時に読み込まれていた。2問目は他の推論プロセスがいなくなるのを待ってから始めたが、直後に再び起動した。競合の寄与は分離できていない。[要求記録](evidence/lab_stage3.jsonl)の1件目は、保存前に例外が発生したため、事前コミット `ffdcb63` の要求とサーバーログから復元した。2件目はエラーを直接記録した。生成トークン数は不明。

要件は10問中9問以上で、列の順・回答コードの割当・メニュー順を反転した全8配置で初手と結果別の二手目が正しいこと。回答を得られなかった2問は運用上の失敗に含めた。残り8問が通っても上限は8問なので再試行せず停止した。8問は未実施。Museが内容を誤った事例は観測していない。課題の余地と練習の確認、12組の比較、確認試験の規模決定には進んでいない。

検算では、表示された表から各分岐の重みを集計するプログラムが、全計画を列挙する採点器と開発10問の全80配置で一致した。これは正しい手順を人が実装した場合の確認である。本人が自力で選べるかは不明。段階3は保留し、今回の確認を独立仮説の実績には算入しない。
