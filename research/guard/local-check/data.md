# Turbine data

[Gas Turbine CO and NOx Emission Data Set](https://doi.org/10.24432/C5WC95), UCI Machine Learning Repository (2019), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [data description](https://archive.ics.uci.edu/dataset/551/gas+turbine+co+and+nox+emission+data+set) identifies the plant shared with CCPP. These are ordered observations from a later period for the held years. We extracted the year, AT, AP, AH, AFDP and TEY in that order from the first 1,080 rows of 2011 and all of 2014 and 2015. Rows may not be consecutive hours. No resampling across years.

~~~sh
archive=$(mktemp)
curl -fLsS 'https://archive.ics.uci.edu/static/public/551/gas+turbine+co+and+nox+emission+data+set.zip' -o "$archive"
uv run python local_check.py --extract "$archive" | diff - evidence/turbine.csv
~~~
