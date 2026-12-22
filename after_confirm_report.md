## 16記録を二分し両方で支持された変更だけ採用する

#298 ・ `after_confirm_protocol.md`

元の標本列で悪化3.05→0.14%、平均利益4.50→1.91pt。新しい標本列でも悪化3.34→0.21%、利益4.40→2.01pt。誤修正は減るが、後者の利益維持率46%で75%条件に届かなかった。

各半分に特定の観測がほぼ無い場合も、強い反証がある場合と同じ扱いになる。次は全件を使い、任意の1記録を除いても優勢な場合に限る案を別の標本列で検証する。新しい乱数でも元の装置とAIの回答は同じである。

### 再現
`uv run python after_confirm.py | diff - evidence/after_confirm.json`

`uv run python -m unittest test_after_confirm` と Ruff の検査を実施。計算・再解析のみ。新規モデル推論なし。
