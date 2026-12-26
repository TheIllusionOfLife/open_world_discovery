# 北京の実測記録

Song Chen (2017), [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 同じ都市の12測定局。気象情報は近隣の観測所による。#379 と原資料と暦を共有する。正午のデータは使わない。

変換後のCSVは月・局ごとに1行。毎日0時、6時、13時、18時から3時間後までの変化を順に収録した。気温上昇、SO2上昇、O3低下、露点上昇、CO上昇、PM2.5上昇、NO2上昇の順に7ビット。変化なしは0。両端のいずれかで一変数でも欠ければ「-」とした。月内で完全な組が64件に満たない局を比較から外すため、欠測が多い環境での性能は分からない。

2013年3月から最初の12か月は開発専用。初手をCOとする案ではPM2.5で初手だけの正答率が、二手目の候補を状態ごとに事後選択した上限を超えた。初手を気温にした案では、開発用128局・月の評価時の測器が本人向けと交換で異なる頻度がPM2.5で約35%、NO2で約33%だった。これは開発用の局・月に等重みを置いた確認で、本評価は月の重みを等しくする。本評価の局・期間を元に課題を差し替えていない。

新しい出力先で原資料と照合できる。通常の再現には同梱CSVのみを使う。

```sh
mkdir -p runs/381
curl -fLsS https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip -o runs/381/bj.zip
uv run python -c 'import air_lessons as a; a.extract("runs/381/bj.zip","runs/381/bj-rebuild.csv")'
cmp runs/381/bj-rebuild.csv evidence/air_windows.csv
```
