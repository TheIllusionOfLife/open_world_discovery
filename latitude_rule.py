"""Replace an unlabeled measurement pilot with a frozen latitude split."""

from itertools import combinations
from fractions import Fraction as F
import json
from statistics import mean
import site_pair as p
import cold_probe as c
from sounding_choice import ROOT, read

SITES = [72681, 72662, 72634, 72659, 72764, 72776, 72768, 72747]
LAT = (43.5672, 44.0453, 44.9075, 45.4556, 46.7717, 47.4614, 48.2067, 48.5647)
SHA = "4ba276d38f214a8860d57b3eadd98dd2c6a7daac894d602d8d3cfb7721bd2bc3"


def geo(degrees):
    return 200 if degrees >= 46.26515 else 70


def rank(uplift):
    """Number of allocations at least as good, for the presorted latitude vector."""
    result = sum(uplift[4:])
    return sum(sum(v) >= result for v in combinations(uplift, 4))


def compare(book, rows, geography, pilot):
    data = p.score(book, rows)
    paired = [0] * 3
    for _, h in rows:
        _, a = p.outcomes(book, h)
        paired[{1: 0, -1: 1, 0: 2}[a[geography] - a[pilot]]] += 1
    data.update(paired=paired, geography=geography, pilot=pilot)
    return data


def load_sites():
    return read(ROOT / "latitude_rule.csv", SHA, [(s, 2024, 2025) for s in SITES])


def run():
    book = c.fit(c.load()[0])
    rates, _ = p.donors(book)
    records = []
    accuracy = []
    net = 0
    for s, lat, rows in zip(SITES, LAT, load_sites(), strict=True):
        base = [r for r in rows if r[0][:4] == "2024"]
        later = rows[len(base) :]
        if len(base) < 48 or len(later) < 100:
            return dict(summary={"insufficient": s})
        h = p.pilot_bins(book, base)
        g, a = geo(lat), p.choose(h, rates)
        item = compare(book, later, g, a)
        item.update(site=s, lat=lat, hist=h)
        records.append(item)
        scores = {q: F(k, len(later)) for q, k in item["hits"].items()}
        accuracy.append(
            dict(
                geo=scores[g],
                pilot=scores[a],
                low=scores[70],
                high=scores[200],
                oracle=max(scores.values()),
            )
        )
        net += item["hits"][a] - item["hits"][g]
    pos = rank([r["high"] - r["low"] for r in accuracy])
    diff = {k: [r["geo"] - r[k] for r in accuracy] for k in accuracy[0] if k != "geo"}
    avg = {k: mean(d) for k, d in diff.items()}
    checks = dict(
        pilot_mean=avg["pilot"] >= F(-5, 1000),
        pilot_worst=min(diff["pilot"]) >= F(-3, 100),
        low=avg["low"] >= F(5, 1000),
        high=avg["high"] >= F(5, 1000),
        ceiling=avg["oracle"] >= F(-15, 1000),
        allocation=pos <= 17,
    )
    return dict(
        summary=dict(
            n=sum(r["n"] for r in records),
            different=sum(r["geography"] != r["pilot"] for r in records),
            accuracy={k: float(mean(r[k] for r in accuracy)) for k in accuracy[0]},
            gains={k: float(z) for k, z in avg.items()},
            worst={k: float(min(v)) for k, v in diff.items()},
            rank=pos,
            net_pilot=net,
            per_reading=net / 384,
            checks=checks,
            passed=all(checks.values()),
        ),
        omit={
            k: [float(mean(v[:i] + v[i + 1 :])) for i in range(8)]
            for k, v in diff.items()
        },
        sites=records,
    )


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
