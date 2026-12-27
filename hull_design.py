"""Can a shared hull measurement grid help without transferring response values?"""

import json
from collections import defaultdict
from hashlib import sha256
from itertools import combinations
from statistics import fmean
from plant_cases import ROOT

SLOTS = (2, 4, 6, 8, 10, 12)
TARGETS = (1, 3, 5, 7, 9, 11)


def read():
    p = ROOT / "pulse_yacht.txt"
    if (
        sha256(p.read_bytes()).hexdigest()
        != "e49419685cd7e6d84f6a4b6405cd052b1922e8c1df10d2ca4660adf1c0329bfd"
    ):
        raise ValueError("changed")
    d = defaultdict(dict)
    for row in p.read_text().splitlines():
        *k, f, y = map(float, row.split())
        if round(1000 * f) in d[tuple(k)]:
            raise ValueError("duplicate speed")
        d[tuple(k)][round(1000 * f)] = y
    src = []
    test = []
    for k, v in sorted(d.items()):
        (src if k[0] == -2.3 else test).append((k, [v[i] for i in range(125, 451, 25)]))
    return src[:8], src[8:], test


def error(y, pair):
    def gap(i):
        a = max(j for j in [0, *pair] if j < i)
        b = min(j for j in [*pair, 13] if j > i)
        return abs(y[i] - (y[a] + (y[b] - y[a]) * (i - a) / (b - a)))

    return fmean(map(gap, TARGETS))


def designs(src, n):
    choices = list(combinations(SLOTS, n))

    def geo(power):
        def score(ids):
            return sum(
                (
                    (125 + 25 * i) ** power * (n + 1)
                    - (125**power * (n + 1 - j) + 450**power * j)
                )
                ** 2
                for j, i in enumerate(ids, 1)
            )

        return min(choices, key=score)

    def model(power):
        y = [((125 + 25 * i) / 450) ** power for i in range(14)]
        return min(choices, key=lambda p: round(error(y, p), 9))

    p = min(choices, key=lambda z: round(fmean(error(y, z) for k, y in src), 10))
    return dict(
        emp=p, G1=geo(1), G2=geo(2), G3=geo(3), H3=model(3), H4=model(4), H6=model(6)
    )


def record(k, y, table):
    losses = []
    for n, d in enumerate(table, 1):
        opt = [error(y, p) for p in combinations(SLOTS, n)]
        losses.append(
            dict(
                uniform=fmean(opt),
                oracle=min(opt),
                **{name: error(y, p) for name, p in d.items()},
            )
        )
    return dict(
        key=list(k),
        loss=losses,
        gains={
            key: [row[key] - row["emp"] for row in losses]
            for key in losses[0]
            if key != "emp"
        },
    )


def common_grid(test, table):
    """Retrospective bound. The primary decision has already been made."""
    out = []
    for n, row in enumerate(table, 1):
        scores = {
            p: fmean(error(y, p) for _, y in test) for p in combinations(SLOTS, n)
        }
        best = min(scores, key=scores.get)
        out.append(
            dict(
                n=len(scores),
                indices=list(best),
                mae=scores[best],
                gain_over_H6=scores[row["H6"]] - scores[best],
            )
        )
    return out


def run():
    source, dev, test = read()
    table = [designs(source, b) for b in range(1, 6)]
    changes = [
        [list(designs(source[:i] + source[i + 1 :], b)["emp"]) for b in range(1, 6)]
        for i in range(8)
    ]
    hulls = [record(k, y, table) for k, y in test]
    summary = {}
    for key in hulls[0]["gains"]:
        gains = [fmean(r["gains"][key]) for r in hulls]
        omitted = [fmean(gains[:i] + gains[i + 1 :]) for i in range(len(gains))]
        summary[key] = dict(
            gain=fmean(gains),
            wins=sum(round(x, 10) > 0 for x in gains),
            worst=min(gains),
            best=max(gains),
            omit=[min(omitted), max(omitted)],
            overlap=[i for i, t in enumerate(table, 1) if t.get(key) == t["emp"]],
            room=fmean(row[key] - row["oracle"] for r in hulls for row in r["loss"]),
        )
    passed = all(
        summary[k]["wins"] >= 9 and summary[k]["gain"] >= 0.05
        for k in ("G1", "uniform")
    )
    additional = passed and all(
        summary[k]["gain"] >= 0.01 for k in ("G2", "G3", "H3", "H4", "H6")
    )
    return dict(
        summary=dict(
            passed=passed,
            additional=additional,
            mae=fmean(row["emp"] for r in hulls for row in r["loss"]),
            stats=summary,
        ),
        designs=[{k: list(v) for k, v in t.items()} for t in table],
        omitted=changes,
        dev=[record(k, y, table) for k, y in dev],
        hulls=hulls,
        posthoc_common_grid=common_grid(test, table),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
