# $(uv run python -c 'import json;print(json.load(open("research/guard/assay-advice/protocol.json"))["question"])')

#298 の問いに戻り、練習後に助言を切った。赤・白それぞれ別の記録で学んだ教え手が、練習32例のうち16例だけ密度に応じて次の検査を提案した。受け手は選んだ検査の成否から学び、評価には密度帯別の4つの選択だけを残した。[実測データの出所](data.md)。

| アルコール度数10.5以上の予測 | 単独 | 助言を並べ替えて再利用 | 密度に応じた助言 |
|---|---:|---:|---:|
| 赤 | 72.31% | 72.85% | 73.27% |
| 白 | 81.83% | 84.24% | 84.22% |

単独には平均1.68ポイント勝ったが、助言の再利用には0.20ポイント。双方に1ポイント以上という条件は満たさなかった。評価後に最良の検査を選べたとしても、密度帯で検査を変える利得は固定検査に対して赤0.68ポイント、白0だった。次は予測したい項目が変わるときに、目的に応じて測定を選ぶ能力が残るかを問う。

各色12履歴は教え手と評価試料を共有する。実測値を使った学習器の比較であり、固定重みのLLMの学習効果は未測定。

[事前計画](protocol.json) ・ [結果](../../../evidence/assay_advice.json) ・ [判断](analysis.json)

```sh
uv run python -m unittest test_assay_advice
uv run python assay_advice.py | diff - evidence/assay_advice.json
```
