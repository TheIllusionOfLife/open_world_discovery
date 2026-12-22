## 新しい4記録だけで旧手順の誤用を止められるか

#298 ・ `after_screen_protocol.md`

同じ環境で無条件併合+4.48pt、新4件のみ+1.11pt、両方の支持を要求すると+1.05pt。極性逆では順に−16.29、+1.11、−0.05pt。大きな損害を抑えても新4件だけに勝てず、判定は不通過。

4件を無作為に得ると違いを見分ける観測が入らないことがある。次は旧記録から2つの予測を作り、予測が食い違う事例に限って答えを問い合わせる。ラベル取得と候補の収集を別々に数える。

### 再現
`uv run python after_screen.py | diff - evidence/after_screen.json`

`uv run python -m unittest test_after_screen` と Ruff の検査を実施。計算・再解析のみ。新規モデル推論なし。
