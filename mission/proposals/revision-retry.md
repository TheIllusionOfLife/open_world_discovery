# #466 導入時に進行中だった研究の登録

## 対象と提案

[部分修正の再試行](../../research/guard/revision-retry/report_ja.md) 1件を導入前の履歴に含める。旧形式のまま [事前登録](../../research/guard/revision-retry/protocol.json) と [当時の判定](../../research/guard/revision-retry/analysis.json) を保存する。新しい台帳の実験件数に重ねて加算しない。

## 時系列と判断

- 2027年1月1日19時19分48秒（日本時間）に #465 統合後の `0c72596` から `ae5df03cdc3ecdf4c940b729a347f605027335a9` で事前登録した。
- 同日19時33分22秒に #466 が `2369280645b8548be317d0fc9c207527cf3d3bab` で main に統合された。旧形式の一覧はこの登録を含んでいなかった。
- 所有者がこの1件の移行、再検証とマージを承認した。承認の対象は旧形式の一覧とその固定値、今回の公開基準の同期に限る。研究目的、審査規則、他の登録は維持する。

## 照合

移行前の研究コミット `8f00210db233818a53ded5a2803a131aa35f1d4b` と事前登録、実験コード、測定記録、集計、判定を比較する。旧形式の一覧の差分は `revision-retry` 1行、固定値の更新は `legacy.txt` のみ。統合前に `python3 mission/gate.py tree`、統合後に main で `python3 mission/gate.py verify` を実行する。後者は採用済みの main と固定値を照合する。
