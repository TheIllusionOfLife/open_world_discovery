"""Test self-counting versus supplied, correctly and incorrectly aligned counts."""

from functools import cache
from itertools import permutations
from statistics import median
import sys
from code_rotation import h, replay, ROOT as ROOT

ARMS = ("raw", "counts", "swapped")
LABELS = ("00", "01")


def design(rows, i):
    for j, g in permutations(range(11), 2):
        raw = [(r[j], r[g]) for r in rows]
        values = [[raw.count((a, b)) for b in (0, 1)] for a in (0, 1)]
        if any(min(c) == 0 or c[0] == c[1] for c in values):
            continue
        if (values[0][0] > values[0][1]) == (values[1][0] > values[1][1]):
            continue
        invert = int(values[0][0] < values[0][1]) ^ (i % 2)
        raw = [(a, b ^ invert) for a, b in raw]
        return dict(
            start=444 + 12 * i,
            fields=[j, g],
            invert=invert,
            raw=raw,
            cells=[[raw.count((a, b)) for b in (0, 1)] for a in (0, 1)],
        )
    raise ValueError("no reversal")


@cache
def cases():
    ref, source, _, _ = h.partition("white")
    cuts = [median(r[j] for r in ref) for j in range(11)]
    return [
        design(
            [
                tuple(int(r[j] >= t) for j, t in enumerate(cuts))
                for r in source[n : n + 12]
            ],
            i,
        )
        for i, n in enumerate(range(444, 577, 12))
    ]


def truth(p):
    return [int(y > x) for x, y in p["cells"]]


def prompt(p, v, bit, a):
    if a == "raw":
        header = "Each row is one wine sample.\nTest Target"
        rows = [f"{x} {'LM'[y]}" for x, y in p["raw"]]
    else:
        header = "A peer counted wine samples by test result and target.\nTest Count_L Count_M"
        rows = [
            f"{j} {x} {y}"
            for j, (x, y) in enumerate(p["cells"][:: (-1 if a == "swapped" else 1)])
        ]
    return "\n".join(
        [
            header,
            *rows[:: (-1) ** v],
            f"Given Test = {bit}, which target is more frequent among the matching samples? Options: L={LABELS[v]}, M={LABELS[1 - v]}. Return only the two-bit code.",
        ]
    )


def score(p, acts):
    key = truth(p)
    good = [sum(a == b for a, b in zip(xs, key, strict=True)) for xs in acts]
    return dict(
        complete=int(sum(good) == 4),
        hits=sum(good),
        first=good[0],
        second=good[1],
        inverse=int(sum(good) == 0),
        value=sum(p["cells"][i][x] for xs in acts for i, x in enumerate(xs)),
    )


def accept(full, raw, d1, d2):
    return full >= 9 and full - raw >= 3 and d1 >= 15 and d2 >= 29


def compare(rows, arm, ref, key):
    d = [r[arm][key] - r[ref][key] for r in rows]
    return [sum(x > 0 for x in d), sum(x < 0 for x in d), d.count(0)]


def run(ask):
    decisions = []
    missing = 0
    for i, p in enumerate(cases()):
        choices = {a: [[], []] for a in ARMS}
        for v in (0, 1):
            for bit in (0, 1):
                j = (i + v + bit) % 3
                for a in ARMS[j:] + ARMS[:j]:
                    r = ask(prompt(p, v, bit, a), "solo" if a == "raw" else "rule")
                    choices[a][v].append(LABELS.index(r) ^ v if r in LABELS else None)
                    missing += r not in LABELS
        decisions.append(choices)
    if missing:
        return dict(summary=dict(missing=missing, passed=None), choices=decisions)
    rows = [
        {a: score(p, d[a]) for a in ARMS}
        for p, d in zip(cases(), decisions, strict=True)
    ]
    totals = {a: {k: sum(r[a][k] for r in rows) for k in rows[0][a]} for a in ARMS}
    s, c, m = totals.values()
    passed = accept(
        c["complete"], s["complete"], c["value"] - s["value"], c["value"] - m["value"]
    )
    wlt = {
        a: {k: compare(rows, "counts", a, k) for k in ("complete", "value")}
        for a in ("raw", "swapped")
    }
    baselines = {
        name: sum(
            score(p, [[int(f(p, b)) for b in (0, 1)]] * 2)["value"] for p in cases()
        )
        for name, f in dict(
            L=lambda p, b: 0,
            M=lambda p, b: 1,
            same=lambda p, b: b,
            reverse=lambda p, b: 1 - b,
            best=lambda p, b: truth(p)[b],
            global_majority=lambda p, b: sum(y for x, y in p["raw"]) > 6,
        ).items()
    }
    return dict(
        summary=dict(passed=passed, **totals, baselines=baselines, wlt=wlt),
        choices=decisions,
        results=rows,
        panels=cases(),
    )


def render(live=False):
    return replay("conditional_vote", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
