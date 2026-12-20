## 実測データで停滞と再出発を測る回帰実験を作る

停滞後の探索 · 1/10 · base `main`

I-Cheng Yeh の[Concrete Compressive Strength](https://doi.org/10.24432/C5PK67)（UCI、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。原表を数値CSVに変換し列名を短縮。7材料を小数1桁に丸めたキーで同じ配合の異なる材齢を同一区画に固定。学習は元の値を使う。切片・全入力・log(1+材齢)の最小二乗に式を1本加える。検証RMSEでのみ採択。独立な保留区画は第9件まで採点しない。開発時には単純な比と積を参考に比較。

### 結果と解釈

共通保留227行を封じ、残り803行で8分割を作った。開発RMSEの平均は基準7.2133、セメント量と水量の比7.2468、スラグ量と材齢の対数の積7.1369 MPa。よく知られた比の追加で必ず良くなるわけではない。参考式はCodexが事前に選んだため、同種のヒントから生まれた式は独立発見に含めない。数値試験の厳密等号は丸め誤差を許すよう修正した。

### 次の判断

参考式はGemmaに渡さず、まず同一モデルの2役が直近の提案と評価を共有する6手で停滞の有無を測る。

### 再現

`uv run python shake_lab.py | diff - evidence/shake_lab.json`

`uv run python -m unittest test_shake_lab` と Ruff の検査を実施。
