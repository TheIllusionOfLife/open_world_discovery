"""Isolate a local label cue while changing exactly two observed targets."""

from functools import cache
from itertools import combinations
import sys
from code_rotation import h, available, CODES, replay
from code_rotation import ROOT as ROOT

STARTS = (240, 264, 288, 300, 324, 336, 348, 360, 396, 408, 420, 432)


def best(rows):
    return [
        max(round(12 * h.score(rows, t)) for t in h.PLANS if t[0] == j)
        for j in range(3)
    ]


def exchange(q):
    rows = q["rows"]
    for i, j in combinations(range(12), 2):
        if rows[i][1] == rows[j][1]:
            continue
        alt = [(x, 1 - y if k in (i, j) else y, w) for k, (x, y, w) in enumerate(rows)]
        s = best(alt)
        if (
            s.count(max(s)) == 1
            and s.index(max(s)) != q["roles"][0]
            and max(s) - min(s) == 1
        ):
            return alt, (i, j), s.index(max(s))


@cache
def items():
    cases = []
    for q in available("white", 228):
        match = exchange(q)
        if match is None:
            continue
        changed, ix, b = match
        a = q["roles"][0]
        role = (a, b, 3 - a - b)
        slots = h.ORDERS[len(cases) % 6]
        cols = [role[slots.index(j)] for j in range(3)]
        tables = [
            [(tuple(x[j] for j in cols), y, w) for x, y, w in rows]
            for rows in (q["rows"], changed)
        ]
        cases.append(
            dict(
                start=q["start"],
                cols=cols,
                change=ix,
                rows=tables,
                scores=list(map(best, tables)),
            )
        )
        if len(cases) == 12:
            break
    if tuple(p["start"] for p in cases) != STARTS:
        raise ValueError("panel drift")
    return cases


def codes(v):
    return CODES[v:] + CODES[:v]


def prompt(p, v, t, a):
    order = (0, 1, 2)
    plain = h.View(p["rows"][t], order, codes(v), order).prompt(h.PROTOCOL["rule"])
    header = " ".join(n + "[" + k + "]" for n, k in zip("LMN", codes(v), strict=True))
    return plain if a == "solo" else plain.replace("L M N target", header + " target")


def accept(paired, gain, added, full):
    return paired >= 8 and gain >= 4 and added >= 4 and full >= 3


def score(p, choices):
    original, changed = p["scores"]
    a, b = [s.index(max(s)) for s in (original, changed)]
    pair = sum((i, j) == (a, b) for i, j in choices)
    x = sum(i == a for i, j in choices)
    y = sum(j == b for i, j in choices)
    return dict(
        paired=pair,
        full=int(pair == 2),
        hits=x + y,
        empirical=x,
        synthetic=y,
        switched=sum(i != j for i, j in choices),
        value=sum(original[i] + changed[j] for i, j in choices),
        blind=sum(i == a and (i + 1) % 3 == b for i, j in choices),
    )


def run(ask):
    results = []
    missing = 0
    for i, p in enumerate(items()):
        ans = {a: [[], []] for a in h.ARMS}
        for v in (0, 1):
            for t in (0, 1):
                for a in h.ARMS[:: (-1) ** (i + v + t)]:
                    r = ask(prompt(p, v, t, a), a)
                    j = codes(v).index(r) if r in codes(v) else None
                    ans[a][v].append(j)
                    missing += j is None
        results.append(ans)
    if missing:
        return dict(summary=dict(passed=None, missing=missing), choices=results)
    groups = [
        {a: score(p, d[a]) for a in h.ARMS}
        for p, d in zip(items(), results, strict=True)
    ]

    def total(a):
        return {k: sum(g[a][k] for g in groups) for k in groups[0][a]}

    def wlt(k):
        z = [g["rule"][k] - g["solo"][k] for g in groups]
        return [sum(d > 0 for d in z), sum(d < 0 for d in z), z.count(0)]

    s, r = map(total, h.ARMS)
    fixed_shift = sum(score(p, [(0, 1)] * 2)["paired"] for p in items())
    passed = accept(
        r["paired"], r["paired"] - s["paired"], r["hits"] - s["hits"], r["full"]
    )
    return dict(
        summary=dict(
            passed=passed,
            solo=s,
            rule=r,
            wlt={k: wlt(k) for k in s},
            fixed_shift=fixed_shift,
            uniform=24 / 9,
        ),
        choices=results,
        panels=items(),
        by_panel=groups,
    )


def render(live=False):
    return replay("inline_choice", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
