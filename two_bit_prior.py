"""Retain a fixed two-bit convention before clock transfer."""

import csv
import json
from hashlib import sha256
from statistics import mean
from collections import defaultdict
from tie_archive import archive, study
from spread_days import air as air, case, dates, ROOT as ROOT

HOURS = (1, 7, 14, 19)
DATA = ROOT / "shifted_air.csv"


def load():
    if (
        sha256(DATA.read_bytes()).hexdigest()
        != "7266c54df861fc27eac0c1a0f08c5df00a2a4e103fa981bff3f5def5a2ff9b33"
    ):
        raise ValueError("Unexpected measurement archive")
    raw = {}
    series = defaultdict(dict)
    with DATA.open() as f:
        for x in csv.DictReader(f):
            m, s = x["month"], x["station"]
            raw[m, s] = x["windows"].split()
            series[m][s] = [tuple(map(int, r)) for r in raw[m, s] if r != "-"]
    return series, raw


def code_for(k, bits):
    return bits[k - 5]


def encode(rows):
    return [int(mean(col) > 0) for col in zip(*rows, strict=True)]


def learn():
    training = study([1, 4, 7, 10])
    rows = [
        [
            mean(
                x["pay"]["peer"] - x["pay"]["local"]
                for x in b["cases"]
                if x["target"] == k
            )
            for k in (5, 6)
        ]
        for b in training
    ]
    return dict(
        bits=encode(rows),
        margins=rows,
        fit_cases=sum(len(b["cases"]) for b in training),
        audit_labels=sum(4 * x["n"] for b in training for x in b["cases"] if x["diff"]),
        scoring=sum(x["future"][2] for b in training for x in b["cases"]),
    )


def resolve(x, hist, bits):
    k = x["k"]
    delta = (
        sum((r[x["peer"]] == r[k]) - (r[x["local"]] == r[k]) for r in hist)
        if x["diff"]
        else 0
    )
    ties = x["cluster"]["ties"] / x["n"] if x["diff"] else 0
    wins = x["cluster"]["wins"] / x["n"]
    compact = code_for(k, bits)
    a, b, n = x["future"]
    choices = dict(
        local=0,
        peer=1,
        compact=compact,
        swap=code_for(k, bits[::-1]),
        dynamic=int(delta > 0),
        oracle=int(b > a),
    )
    scores = {s: (a + (wins + ties * p) * (b - a)) / n for s, p in choices.items()}
    return dict(
        k=k,
        dispute=x["diff"],
        tie=ties,
        win=wins,
        history_delta=delta,
        dynamic=choices["dynamic"],
        compact=compact,
        score=scores,
    )


def collect(bits):
    data, raw = load()
    months = sorted(data)
    blocks = []
    for i in range(13, 44, 3):
        a, b, c = months[i : i + 3]
        rows = []
        skipped = []
        history = {}
        for s, local_rows in data[a].items():
            peer = [r for t, rs in data[a].items() if t != s for r in rs]
            d = dates(raw[b, s])
            y = data[c][s]
            if not local_rows or not peer or len(d) < 8 or not y:
                skipped.append([s, len(local_rows), len(peer), len(d), len(y)])
                continue
            hist = archive(data, months, i, s)
            history[s] = len(hist)
            for k in (5, 6):
                x = case(s, k, local_rows, peer, d, y)
                rows.append(
                    resolve(x, hist, bits)
                    | dict(
                        station=s,
                        pair=[x["local"], x["peer"]],
                        n=len(d),
                        future=x["future"],
                    )
                )
        blocks.append(dict(start=a, history=history, skipped=skipped, rows=rows))
    return blocks


def accept(dyn, loc, peer, swap, count, opportunity):
    if not all(opportunity):
        return None
    return dyn >= -0.0005 and min(loc, peer) >= 0.0002 and swap > 0 and count >= 48


def summarize(blocks):
    if not blocks or not all(b["rows"] for b in blocks):
        return dict(passed=None)
    rows = [r for b in blocks for r in b["rows"]]
    d = [r for r in rows if r["dispute"]]
    mass = [sum(r["tie"] for r in d if r["k"] == k) for k in (5, 6)]

    def accuracy(b, a, k=None):
        return mean(r["score"][a] for r in b["rows"] if k is None or r["k"] == k)

    results = {}
    for a in rows[0]["score"]:
        scores = [accuracy(b, a) for b in blocks]
        delta = [accuracy(b, "compact") - accuracy(b, a) for b in blocks]
        results[a] = dict(
            mean=mean(scores),
            gain=mean(delta),
            wlt=[sum(x > 0 for x in delta), sum(x < 0 for x in delta), delta.count(0)],
            targets=[
                mean(accuracy(b, "compact", k) - accuracy(b, a, k) for b in blocks)
                for k in (5, 6)
            ],
            loo=[(sum(delta) - x) / (len(delta) - 1) for x in (max(delta), min(delta))],
        )
    ok = accept(
        *(results[s]["gain"] for s in ("dynamic", "local", "peer", "swap")),
        len(d),
        mass,
    )
    return dict(
        passed=ok,
        cases=len(rows),
        disputes=len(d),
        opportunity=mass,
        mismatch=sum(r["tie"] for r in d if r["dynamic"] != r["compact"]),
        dates=sum(r["n"] for r in rows),
        history_rows=sum(sum(b["history"].values()) for b in blocks),
        labels=4 * len(d),
        full_labels=sum(r["n"] * 4 for r in d),
        future=sum(r["future"][2] for r in rows),
        policies=results,
    )


def run():
    fit = learn()
    blocks = collect(fit["bits"])
    return dict(summary=summarize(blocks), fit=fit, blocks=blocks)


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
