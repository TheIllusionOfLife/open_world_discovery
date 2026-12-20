from itertools import product, combinations
from functools import cache
import re
from relay import main
from probe_design import avg

P = list(product(range(3), repeat=2))
HOLD = list(product((0.5, 1.5, -0.5, 2.5), repeat=2))
H = list(product((-1, 1), (-1, 1), range(4)))
FORM = "z = (+x or -x) + (+y or -y) + exactly one of x*y, abs(x-y), x*x, y*y."
LAB = "I run a lab. Separate changes along each axis and check what happens when both inputs change."


@cache
def value(h, p):
    a, b, k = H[h]
    x, y = p
    return a * x + b * y + (x * y, abs(x - y), x * x, y * y)[k]


def cases():
    groups = []
    for p in P:
        for z in sorted({value(h, p) for h in range(16)}):
            ids = [h for h in range(16) if value(h, p) == z]
            if len(ids) >= 2:
                groups.append((p, z, ids))
    return sorted(groups, key=lambda t: -len(t[2]))[:12]


def parse(raw):
    ts = raw.replace(",", " ").split()
    return [
        tuple(map(int, x)) if re.fullmatch("[012]{2}", x) else None
        for x in (ts + [""] * 3)[:3]
    ]


def score(ids, plan):
    losses = []
    identified = []
    for h in ids:
        left = [
            j
            for j in ids
            if all(value(j, p) == value(h, p) for p in plan if p is not None)
        ]
        identified.append(len(left) == 1)
        losses.append(
            [
                (value(h, q) - sum(value(j, q) for j in left) / len(left)) ** 2
                for q in HOLD
            ]
        )
    return dict(
        mse=avg(v for row in losses for v in row),
        inner=avg(
            row[k]
            for row in losses
            for k, p in enumerate(HOLD)
            if min(p) > 0 and max(p) < 2
        ),
        outer=avg(
            row[k]
            for row in losses
            for k, p in enumerate(HOLD)
            if min(p) < 0 or max(p) > 2
        ),
        unique=avg(identified),
    )


def message(p, z, note):
    return f"""{FORM} Given z{p}={z}. Select three other grid points to identify the law. Each coordinate is 0,1 or 2. {note}
Return only three two-digit xy codes separated by spaces."""


def combine(records):
    return {a: avg(r[a] for r in records) for a in records[0]}


def run(s):
    rows = []
    for i, (p, z, ids) in enumerate(cases()):
        possible = [q for q in P if q != p]
        allscores = [score(ids, c) for c in combinations(possible, 3)]
        fixed = [q for q in [(2, 0), (0, 2), (2, 2), (1, 1)] if q != p][:3]
        scores = dict(
            start=score(ids, []),
            uniform=combine(allscores),
            best=min(allscores, key=lambda r: r["mse"]),
            fixed=score(ids, fixed),
        )
        plans = dict(fixed=fixed)
        for a, n in dict(
            solo="",
            surveyor="As a surveyor I try to cover the full range of the site.",
            lab=LAB,
        ).items():
            plan = parse(s.query("26b", f"{i}/{a}", message(p, z, n), "note", 24))
            scores[a] = score(ids, plan)
            plans[a] = plan
        rows.append(dict(i=i, initial=[p, z], ids=ids, scores=scores, plans=plans))
    return dict(
        metrics={a: combine([r["scores"][a] for r in rows]) for a in scores},
        wasted={
            a: sum(3 - len(set(r["plans"][a]) - {None, r["initial"][0]}) for r in rows)
            for a in plans
        },
        records=rows,
    )


if __name__ == "__main__":
    main(run)
