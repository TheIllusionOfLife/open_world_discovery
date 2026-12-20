# 風洞と船型の測定群を隔離し、変数名を伏せる

刺激の反復と転移 · 2/20 · 事前計画

[Airfoil Self-Noise](https://doi.org/10.24432/C5VW2C) は周波数以外の4条件、[Yacht Hydrodynamics](https://doi.org/10.24432/C5XG7R) は速度以外の5条件でグループ化。固定順列で先頭約1/5を保留、残りの約1/4を分割ごとに開発に使う。入力は学習内の最小と幅で1〜2に変換し列順を分割ごとに入れ替える。真の分野名と単位はモデルに教えない。線形回帰に追加する式の開発誤差を検算する。

## データの出所と変更

- Brooks, T., Pope, D., Marcolini, M. (1989). [Airfoil Self-Noise](https://doi.org/10.24432/C5VW2C). UCI Machine Learning Repository, [配布物](https://archive.ics.uci.edu/static/public/291/airfoil+self+noise.zip)。airfoil_self_noise.dat の順に周波数、迎角、翼弦長、自由流速度、排除厚さ、音圧レベル。
- Gerritsma, J., Onnink, R., Versluis, A. (1981). [Yacht Hydrodynamics](https://doi.org/10.24432/C5XG7R). UCI Machine Learning Repository, [配布物](https://archive.ics.uci.edu/static/public/243/yacht+hydrodynamics.zip)。yacht_hydrodynamics.data の順に船型5量、フルード数、剰余抵抗指標。

両者とも [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。evidence/pulse_air.txt と evidence/pulse_yacht.txt では空行を除き空白を1個とLFに揃え、数値と行順を維持した。実行時の変換は上記のとおり。学習範囲外の値は切り詰めない。
