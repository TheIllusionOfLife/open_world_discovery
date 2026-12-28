# Solar measurements

N.-R. Linca, T.-E. Rebedea, S. Ruseti and M. Dascalu (2026), [Two-Site Solar PV Inverter & Weather Dataset (Romania)](https://github.com/upb-nlp/PV-Generation-Dataset/tree/e14509a8c7f8d12a63afbedb052a8f6caa8c98fa), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original repository combines inverter outputs with [Open-Meteo](https://open-meteo.com/) weather and solar position derived using pvlib. We retained six fields from the two hourly files, filtered for complete daylight observations with elevation above five degrees, added a site identifier and combined the records. Zero generation is retained.

| Site | Original hours | Missing one or more fields | Elevation at most 5° | Both excluded | Retained | Final hours outside a full group |
|---|---:|---:|---:|---:|---:|---:|
| a | 13,031 | 266 | 6,957 | 157 | 5,965 | 25 |
| b | 9,504 | 175 | 5,068 | 108 | 4,369 | 4 |

Reconstruct the extract from the project root. The script checks the two input digests before use.

~~~sh
folder=$(mktemp -d)
rev=e14509a8c7f8d12a63afbedb052a8f6caa8c98fa
for site in site_a site_b; do
  gh api -H 'Accept: application/vnd.github.raw+json' "repos/upb-nlp/PV-Generation-Dataset/contents/$site/${site}_hourly_weather.csv?ref=$rev" >"$folder/$site.csv"
done
uv run python solar_transfer.py --extract "$folder" | diff - evidence/solar_hours.csv
~~~
