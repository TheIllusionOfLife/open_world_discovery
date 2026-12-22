## 1件を抜いても有利な枝だけに変更すると利益を保てるか

#298 ・ `after_robust_protocol.md`

悪化率は3.62%から0.64%に下がったが、平均利益は4.50ptから3.20ptへ低下。維持率71.2%で事前条件を満たさない。わずかな差でも条件を動かさず、同じ分布での調整を終える。

1件への依存を避けても、古い装置に由来する共通の偏りは消せない。次は極性が異なる記録を混ぜ、採用する基準と履歴の由来を切り分ける。

### 再現
`uv run python after_robust.py | diff - evidence/after_robust.json`

`uv run python -m unittest test_after_robust` と Ruff の検査を実施。計算・再解析のみ。新規モデル推論なし。
