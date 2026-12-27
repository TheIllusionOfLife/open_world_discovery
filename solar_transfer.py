"""Transport the frozen plant casebook without local outcome histories."""

import csv
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
import plant_cases as pc

FIELDS = "datetime_utc ghi_wm2 solar_elevation_deg temp_c humidity_pct active_power_kw".split()
RAW = {
    "a": "295509cb2b0e332f81cbe63c7462f15eb29ffe84930b836df2e1a19d8537786d",
    "b": "4cc144a101d6953895b66dcdf47f5058eab4952a6a6954840b10f041d3ddf4b1",
}
DERIVED = {
    "a": "2bd6643fc68685652323230a46729f0507e1d1f30467e33b448128fa57dc3079",
    "b": "75fa75add192602d9c6fefb8319c0c1bee6af798246a67e982c865b66d4a0b0c",
}
FILE = pc.ROOT / "solar_hours.csv"


def extract(folder):
    yield ",".join(["site", *FIELDS])
    for site in RAW:
        f = folder / f"site_{site}.csv"
        if sha256(f.read_bytes()).hexdigest() != RAW[site]:
            raise ValueError("source pin")
        with f.open(newline="") as stream:
            for row in csv.DictReader(stream):
                if (
                    all(row[k] for k in FIELDS)
                    and float(row["solar_elevation_deg"]) > 5
                ):
                    yield ",".join([site, *[row[k] for k in FIELDS]])


def rows(site):
    lines = [
        s
        for s in FILE.read_text().splitlines(keepends=True)
        if s.startswith(site + ",")
    ]
    if sha256("".join(lines).encode()).hexdigest() != DERIVED[site]:
        raise ValueError("wrong solar data")
    data = sorted(csv.reader(lines), key=lambda r: r[1])
    Random("plant-transport/" + site).shuffle(data)
    return [tuple(map(float, r[2:])) for r in data]


def blocks(site):
    data = rows(site)
    return [data[i : i + 45] for i in range(0, len(data) - 44, 45)]


@cache
def source():
    return [pc.observe(t) for t in pc.panels()[8:64]]


def apply(data, archive):
    plans = [pc.choose(pc.describe(r), archive) for r in data]
    out = []
    for plan, r in zip(plans, data, strict=True):
        loss = pc.losses(r)
        out.append(dict(**plan, loss=loss, gain=loss[plan["a"]] - loss[plan["b"]]))
    return out


def deletions(trials, archive):
    out = []
    for j in range(len(archive)):
        reduced = archive[:j] + archive[j + 1 :]
        out.append(
            pc.contrasts(
                [
                    (
                        r["gain"],
                        pc.choose({k: r[k] for k in ("a", "b", "delta")}, reduced)[
                            "accept"
                        ],
                    )
                    for r in trials
                ]
            )
        )
    return out


def passes(flags):
    return len(flags) == 2 and all(flags)


def run():
    reports = {}
    records = {}
    for site in RAW:
        groups = blocks(site)
        dev = apply(groups[:8], source())
        held = apply(groups[8:], source())
        pairs = [(r["gain"], r["accept"]) for r in held]
        omitted = [
            pc.contrasts(pairs[:j] + pairs[j + 1 :])[0] for j in range(len(pairs))
        ]
        cut = deletions(held, source())
        perm = pc.permuted(source(), held)
        scores = pc.summarize(held)
        reports[site] = dict(
            **scores,
            intervals=pc.intervals(pairs),
            n=len(held),
            held_omit=[min(omitted), max(omitted)],
            source_omit=[[min(v), max(v)] for v in zip(*cut, strict=True)],
            shuffle_mean=perm["mean"],
            shuffles_at_least=sum(
                g >= scores["gain_vs_A_B_rate"][0] for g in perm["draws"]
            ),
        )
        records[site] = dict(dev=dev, held=held, source_omit=cut, permuted=perm)
    return dict(
        passed=passes([r["passed"] for r in reports.values()]),
        sites=reports,
        records=records,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), indent=2))
