"""Test matched evidence filtering against complete and deliberately misrouted reports."""

import sys
from claim_check import replay, total, ROOT as ROOT

ARMS = ("full", "correct", "wrong")


def table(i):
    ds = [1 + i, 18 + 5 * i % 16][:: (-1) ** (i // 2)]
    return [
        (50 + d * (-1) ** (i + b), 50 - d * (-1) ** (i + b)) for b, d in enumerate(ds)
    ]


def prompt(i, b, c, a):
    cells = table(i)
    rows = [f"{'AB'[j]} {x} {y}" for j, (x, y) in enumerate(cells)]
    if a == "full":
        lines = rows[:: (-1) ** (i // 4)]
    else:
        x, y = cells[b if a == "correct" else 1 - b]
        lines = [f"{'AB'[b]} {x} {y}"]
    return "\n".join(
        [
            "Batch Sensor_L Sensor_M",
            *lines,
            f"Peer claim: For batch {'AB'[b]}, sensor {'LM'[c]} recorded more detections than the other sensor.",
            "Check the claim against the counts. Reply agree if supported, disagree if contradicted.",
        ]
    )


def score(i, acts):
    cells = table(i)
    expected = [x > 50 for row in cells for x in row]
    ok = [x == v for x, v in zip(expected, acts, strict=True)]
    n = sum(ok)
    first = i // 4 % 2
    small = i // 2 % 2
    return dict(
        full=int(n == 4),
        hits=n,
        correct_accept=sum(a and x for a, x in zip(acts, expected, strict=True)),
        false_accept=sum(a and not x for a, x in zip(acts, expected, strict=True)),
        small=sum(ok[2 * small : 2 * small + 2]),
        first=sum(ok[2 * first : 2 * first + 2]),
    )


def accept(full, gain, added, margin):
    return full >= 12 and gain >= 5 and added >= 12 and margin >= 24


def wlt(rows, a, b, k):
    d = [r[a][k] - r[b][k] for r in rows]
    return [sum(x > 0 for x in d), sum(x < 0 for x in d), d.count(0)]


def run(ask):
    data = []
    missing = 0
    for i in range(16):
        acts = {a: [] for a in ARMS}
        for b in (0, 1):
            for c in (0, 1):
                start = (i + b + c) % 3
                for a in ARMS[start:] + ARMS[:start]:
                    val = ask(prompt(i, b, c, a), a, ("agree", "disagree"))
                    acts[a].append(val)
                    missing += val is None
        data.append(acts)
    if missing:
        return dict(summary=dict(missing=missing, passed=None))
    rows = [{a: score(i, r[a]) for a in ARMS} for i, r in enumerate(data)]
    totals = {a: total(rows, a) for a in ARMS}
    f, r, w = totals.values()
    passed = accept(
        r["full"], r["full"] - f["full"], r["hits"] - f["hits"], r["hits"] - w["hits"]
    )
    changes = {
        a: {k: wlt(rows, "correct", a, k) for k in ("full", "hits")}
        for a in ("full", "wrong")
    }
    return dict(
        summary=dict(**totals, wlt=changes, passed=passed),
        tables=list(map(table, range(16))),
        choices=data,
        results=rows,
    )


def render(live=False):
    return replay("row_filter", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
