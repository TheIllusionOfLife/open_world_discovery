from relay import main
from itertools import product
from forge_scope import GRID, laws, signatures
from forge_experiment import log
from forge_bench import write, VARS
from forge_author import score, parse

QS = [1, 11, 13, 15]


def contexts():
    t = signatures(QS)
    return [(t[:8].index(u), i) for i, u in enumerate(t[8:], 8) if u in t[:8]]


def form(i):
    a = i % 4 if i < 8 else (i - 8) % 2 if i < 10 else i - 10
    b = (a + (1 if i < 8 else 2)) % 4
    return VARS[a] + "*" + (VARS[b] if i < 4 or 8 <= i < 10 else "(1-" + VARS[b] + ")")


def vector(e):
    return tuple(score(e, x) for x in GRID)


def verify(h, u, e):
    old = laws()[h]
    v = vector(e)
    status = (
        "invalid"
        if not parse(e)
        else "inconsistent"
        if any(v[j] != old[j] for j in QS)
        else "same"
        if old == v
        else "probe"
    )
    j = max(range(16), key=lambda j: abs(v[j] - old[j])) if status == "probe" else None
    adopt = j is not None and abs(v[j] - laws()[u][j]) < abs(old[j] - laws()[u][j])
    chosen = e if adopt else form(h)
    exact = all(
        score(chosen, x) == score(form(u), x) for x in product((0, 0.5, 1), repeat=4)
    )
    return dict(status=status, j=j, adopt=adopt, exact=exact)


def task(h):
    return f"{log(QS, h)}. Current law {form(h)} fits. Propose a different law matching all readings. A product of two variables, possibly complementing one. No division. Omit irrelevant variables. "


def run(s):
    rs = []
    cache = {}
    for h, u in contexts():
        names = " and ".join(v for v in VARS if v in form(u))
        plans = {}
        for a, n in dict(
            solo="",
            cross="I wire panels. Consider opposite positions in DCST, not adjacent.",
            decoy="I wire panels. Consider adjacent positions in DCST.",
            names=f"Only use {names}.",
        ).items():
            msg = task(h) + n
            if msg not in cache:
                cache[msg] = write(s, f"{u}/{a}", msg)
            plans[a] = cache[msg]
        rs.append(
            dict(
                h=h,
                u=u,
                plans=plans,
                new={a: verify(h, u, e) for a, e in plans.items()},
                old={a: verify(h, h, e) for a, e in plans.items()},
            )
        )
    return dict(
        metrics={
            a: dict(
                found=sum(t["new"][a]["exact"] for t in rs),
                broke=sum(not t["old"][a]["exact"] for t in rs),
                checks=sum(t["new"][a]["j"] is not None for t in rs),
            )
            for a in rs[0]["plans"]
        },
        records=rs,
    )


if __name__ == "__main__":
    main(run)
