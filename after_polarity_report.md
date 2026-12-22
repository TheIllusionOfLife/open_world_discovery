## 過去の分岐を使い回した場合の誤適用を定量化する

#298 ・ `after_polarity_protocol.md`

判定器の極性を無視すると、最適な初手が分かっていても両系列75%。固定82.42%にも負けた。極性まで使う機械は100%、95%で最適だった。従って初手の成否と二手目の使い分けを分けて採点する。

表示するのは重み付き候補表。実機の正解は隠す。信号のラベルを変えても最適木が同型という限界は残る。次は明示された木を別の校正盤で正しく実行できるかを検査する。

### 再現
`uv run python after_polarity.py | diff - evidence/after_polarity.json`

`uv run python -m unittest test_after_polarity` と Ruff の検査を実施。計算・再解析のみ。新規モデル推論なし。
