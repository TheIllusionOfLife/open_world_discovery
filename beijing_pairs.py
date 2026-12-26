"""Transform Song Chen's UCI 501 (CC BY 4.0) to complete paired noon bits."""

import csv
from datetime import date, timedelta
from hashlib import sha256
import io
from pathlib import Path
import sys
from zipfile import ZipFile

FIELDS = "PM2.5 SO2 NO2 O3 CO TEMP DEWP WSPM".split()


def encode(rows):
    noon = {}
    for row in rows:
        if int(row["hour"]) != 12 or any(row[k] == "NA" for k in FIELDS):
            continue
        d = date(*(int(row[k]) for k in ("year", "month", "day")))
        if d in noon:
            raise ValueError("duplicate")
        noon[d] = [float(row[k]) for k in FIELDS]
    for year in range(4):
        start = date(2013 + year, 3, 1)
        for i in range(182 + int(year == 2)):
            a = start + timedelta(days=2 * i)
            b = a + timedelta(days=1)
            if a in noon and b in noon:
                yield (
                    year,
                    i,
                    sum(
                        (y >= x) << j
                        for j, (x, y) in enumerate(zip(noon[a], noon[b], strict=True))
                    ),
                )


def extract(path):
    raw = Path(path).read_bytes()
    if (
        sha256(raw).hexdigest()
        != "b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4"
    ):
        raise ValueError("archive changed")
    with ZipFile(io.BytesIO(raw)) as outer:
        archive = outer.read("PRSA2017_Data_20130301-20170228.zip")
    print("station,year,pair,bits")
    with ZipFile(io.BytesIO(archive)) as z:
        for filename in sorted(z.namelist()):
            if filename.endswith(".csv"):
                name = Path(filename).name.split("_")[2]
                for row in encode(
                    csv.DictReader(io.StringIO(z.read(filename).decode()))
                ):
                    print(name, *row, sep=",")


if __name__ == "__main__":
    extract(sys.argv[1])
