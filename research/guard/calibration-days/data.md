# 電力記録の出典と加工

[Building Data Genome 2](https://github.com/buds-lab/building-data-genome-project-2/tree/9b97ccbe90096aff42ed4fd6493bf7ae692d7118) の生の電力記録を使用。Miller, C., Kathirgamanathan, A., Picchetti, B. ほか（2020）, [The Building Data Genome Project 2, energy meter data from the ASHRAE Great Energy Predictor III competition](https://doi.org/10.1038/s41597-020-00712-x)。[配布元のライセンス](https://github.com/buds-lab/building-data-genome-project-2/blob/9b97ccbe90096aff42ed4fd6493bf7ae692d7118/LICENSE)に従い、加工した [calibration_hours.csv](../../../evidence/calibration_hours.csv) とそこから得た [calibration_days.json](../../../evidence/calibration_days.json) も [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) で提供する。原著者による本実験の推奨を示すものではない。

- [原資料の説明](https://github.com/buds-lab/building-data-genome-project-2/wiki/Meters-data-features)に従い、建物ごとの現地時刻の値（kWh）を使用。元のファイルは `data/meters/raw/electricity.csv`。IDの最初の区切りまでを地区として、地区別に建物IDを並べ替えて役割を割り当てた。割り当て後の役割と日付は[事前計画](protocol.json)の通り。
- CSVはヘッダーなし。1行が建物ID、役割、その役割が使う全日の数値。1日につき1時から23時まで奇数時の順に12個。元の数値に1を加えて自然対数を取り、100万倍して整数に丸めた。必要な欄に空欄、非有限値、負値が一つでもあればその建物の数値部分をすべて `-` に置き換えた。0と一定値は残した。
- 開発用の3地区は2016年2月1日から、残りの評価用地区は2017年2月6日から、それぞれ土日を飛ばした20日間。教え手には最初の2日、受け手には残る18日を収録した。受け手の最初の8日は調査枠、最後の10日は採点専用。欠測の有無は全期間についてあらかじめ分かるとした。

元ファイルから再抽出する場合はリポジトリ直下で次を実行する。通常の再採点は保存したCSVだけで完結する。

```sh
curl -fL https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/9b97ccbe90096aff42ed4fd6493bf7ae692d7118/data/meters/raw/electricity.csv -o runs/electricity.csv
uv run python calibration_days.py --extract runs/electricity.csv | diff - evidence/calibration_hours.csv
```
