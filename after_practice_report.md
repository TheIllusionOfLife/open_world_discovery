## 別の12課題でMuse本人が書いた実験計画の弱点を記録する

#298 ・ `after_practice_protocol.md`

12要求中、通常停止3件はいずれも最適。残り9件は生成上限で本文なし。無測定を含む正答率70%、最適90%。20ポイントの差は全て未完了に由来し、誤った分岐を提出した履歴はゼロ。

全件無効ではないので予備試験を続ける。ただし本人向けに扱えるのは未完了または成功であり、誤った分岐を直す効果は識別できない。次は提供する問いの内容が再利用群とどれだけ異なるかを先に測る。

### 再現
`uv run python after_practice.py evidence/after_practice.jsonl | diff - evidence/after_practice.json`

`uv run python -m unittest test_after_practice` と Ruff の検査を実施。新規推論の保存記録をオフラインで検証できる。
