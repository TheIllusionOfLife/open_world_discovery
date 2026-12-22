## 本人向けの問いと別履歴向けの問いが実際に異なる割合を測る

#298 ・ `after_questions_protocol.md`

B・Cはともに未完了向け9、成功向け3で、すべて15語。差がつくのは0始まりで1、4、7、8の4組だけ。12組をそのまま主要集計に残すが、8組では入力が一致し個別化を識別できない。Bは別の失敗類型に対する台本で、有用性は未検証。成功数は練習後に合わせた。

次はこの制約下で全群に自作手順を書かせる。完全一致入力は同一モデル・同一シードの回答を共有し、差を人工的に作らない。

### 再現
`uv run python after_questions.py | diff - evidence/after_questions.json`

`uv run python -m unittest test_after_questions` と Ruff の検査を実施。計算・再解析のみ。新規モデル推論なし。
