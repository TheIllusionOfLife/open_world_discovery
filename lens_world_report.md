## 仕組みと配置を変えた合成24課題と実測2分野を固定する

反例からの学習 · 4/20 · 比較元は `codex/lens-trace`

合成の学習180行、開発81行（各列1、1.5、2の全組合せ）、保留240行。入力4列に線形項と1種類の非線形項、独立な小さいノイズを加える。対になる転移先は有効な列を変え、同じ式の丸写しを防ぐ。実測は4列に限定し、同じ4値を同じ群にまとめ約20%を保留、残りを4分割で交代して開発に使う。入力範囲は学習で決定。今回の指標はこの縮小した問題に限る。

- Quinlan, R. (1993). [Auto MPG](https://doi.org/10.24432/C5859H), UCI. [配布物](https://archive.ics.uci.edu/static/public/9/auto+mpg.zip) の auto-mpg.data から馬力欠損行を除き排気量、馬力、重量、加速時間、mpgの順に抽出。
- Cortez, P., Cerdeira, A., Almeida, F., Matos, T., & Reis, J. (2009). [Wine Quality](https://doi.org/10.24432/C56S3T), UCI. [配布物](https://archive.ics.uci.edu/static/public/186/wine+quality.zip) の winequality-red.csv から揮発酸、pH、硫酸塩、アルコール、品質の順に抽出。順序尺度を数値として扱う。

両者とも [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。上記の順で空白区切り、見出しなし。元の行順と数値を維持。

### 結果と限界

合成24課題、燃費392行、赤ワイン1,599行を固定。実測の保留は78群78行と271群317行。各分割で群の重なりはゼロ。合成の開発格子は比較がしやすい反面、学習・保留の連続分布と異なる。転移先も同じ格子だが非線形に関係する列は重ならない。

### 次の判断

まず合成の出発点12件に限定し、各列の残差概要、過去の式と点数だけで4手進める。

### 再現方法

`uv run python lens_world.py | diff - evidence/lens_world.json`

`uv run python -m unittest test_lens_world` と Ruff で検査。
