from relay import main
from itertools import combinations
from statistics import median
from dissent_field import DEV, ds, split, near, draw, avg, errors
from dissent_clash import choose, ask, summary


def switch(v, b):
    return "near" if v > b else "cover"


def paths(k, p, i):
    t = draw(k, p, i + 3000)
    base = t["base"]
    pool = sum(t["batches"], [])
    target = ds(k, p)
    known = ds(k, 0)
    src = split(k)[0]
    chosen = []
    levels = [min(v[j] for j in base) for v in target]
    for _ in range(3):
        h = max(
            (j for j in pool if j not in chosen),
            key=lambda j: sum(
                max(0, u - v[j]) for u, v in zip(levels, target, strict=True)
            ),
        )
        levels = [min(v[h], u) for u, v in zip(levels, target, strict=True)]
        chosen.append(h)
    f = chosen[0]

    def error(j):
        return abs(
            src[j][-1]
            - sum(src[a][-1] for a in near(known[j], [a for a in base if a != j], 3))
            / 3
        )

    v, b = error(f), median(error(j) for j in base)
    rest = sorted([j for j in pool if j != f], key=lambda j: known[f][j])
    routes = dict(cover=chosen, near=[f] + rest[:2], far=[f] + rest[-2:])
    return dict(
        k=k,
        part=p,
        i=i,
        first=f,
        base=base,
        pool=pool,
        routes=routes,
        v=v,
        b=b,
        rule=switch(v, b),
    )


def episode(s, k, p, i):
    t = paths(k, p, i)
    f = t["first"]
    picks = dict(rule=t["rule"], away="far" if t["rule"] == "near" else "cover")
    if i == 0:
        order = ["near", "cover"] if p % 2 else ["cover", "near"]
        msg = f"Spend two more labels. First absolute error {t['v']:.3f}, local median {t['b']:.3f}. Reduce prediction error. Near = inspect neighbors of first case. Cover = reach more target cases."
        for a, n in dict(
            solo="",
            reporter="I report local anomalies. Follow up near a surprising result.",
            tour="I service a region. Broaden coverage when a case surprises you.",
        ).items():
            picks[a] = choose(ask(s, f"{k}/{p}/{a}", msg + " " + n, order), order)
    batches = [
        *t["routes"].values(),
        *([f, x, y] for x, y in combinations([j for j in t["pool"] if j != f], 2)),
    ]
    e = errors(t | dict(batches=batches))["3"]
    loss = dict(zip(t["routes"], e[:3], strict=True))
    loss.update({a: loss[j] for a, j in picks.items()})
    return t | dict(
        loss=loss | dict(uniform=avg(e[3:]), oracle=min(e[3:]), pair=min(e[:2])),
        picks=picks,
    )


def run(s):
    rs = [episode(s, k, p, i) for k in DEV for p in range(1, 5) for i in range(12)]
    return dict(
        metrics=summary(sorted(rs, key=lambda r: -r["i"])),
        subset=summary([r for r in rs if not r["i"]]),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
