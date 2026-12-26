# 観測記録と加工

Song Chen (2017), [Beijing Multi-Site Air Quality, UCI](https://doi.org/10.24432/C5RK5G), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。北京の12地点で2013年3月から4年間に記録した値を加工した。各年3月1日から2日ずつ取り、正午の8変数に欠測がある組を除いた。year は開始年からの番号、pair は年内の組番号。bits は2日目が初日以上なら1。下位から PM2.5、SO2、NO2、O3、CO、TEMP、DEWP、WSPM。各年の末尾で対にならない日は不使用。地点間で天候や観測日を共有する。

```sh
curl -fLsS https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip -o /tmp/beijing.zip
uv run python beijing_pairs.py /tmp/beijing.zip | diff - evidence/beijing_pairs.csv
```
