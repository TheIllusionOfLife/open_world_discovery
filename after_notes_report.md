## 3条件で短い自作手順を凍結し通信を遮断する

#298 ・ `after_notes_protocol.md`

28要求、重複を戻した各群12/12で保存可能。全文を点検し、個別の検査名・数値解は見当たらなかった。異なる文面は27種類。B/Cの差は4組。単独では列挙、未完了への問いでは近似や早期終了の記述が目立つ。記述の違いが実行に移るかは未検証。

練習は等確率で、等確率を前提にした手順もあった。次の評価では重みを明示し、群に応じた補足を一切加えず、初手の完了率とその後の到達可能精度を分ける。

### 再現
`uv run python after_notes.py evidence/after_notes.jsonl | diff - evidence/after_notes.json`

`uv run python -m unittest test_after_notes` と Ruff の検査を実施。新規推論の保存記録をオフラインで検証できる。
