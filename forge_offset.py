from relay import main
from itertools import combinations
from random import Random
import re
from forge_author import read, DEV, avg, value

EDITS = [
    "4*C" + s + "*".join(a)
    for n in (1, 2)
    for a in combinations("DST", n)
    for s in "+-"
]


def rule(raw):
    t = "".join(raw.split())
    if not re.fullmatch(r"[+-][DST](?:\*[DST])?", t) or t.count(t[-1]) > 1:
        return "C"
    return "4*C" + t


def gap(rs):
    ds = []
    for t in rs:
        j = max(range(3), key=lambda j: t["x"][j][1])
        b = t["e"].index(min(t["e"]))
        if t["e"][j] > t["e"][b]:
            ds.append([t["x"][b][a] - t["x"][j][a] for a in (0, 2, 3)])
    return list(map(avg, zip(*ds))) if ds else [0] * 3


def trial(s, i, train, test):
    rng = Random(f"residual/{i}")
    tr = sum([rng.sample([r for r in train if r["k"] == k], 32) for k in DEV], [])
    v = gap(tr)

    def note(sign):
        return (
            "Field audit. When C fails, better batches minus chosen batches average: "
            + ", ".join(f"{a} {b * sign:+.3f}" for a, b in zip("DST", v, strict=True))
        )

    j = max(range(3), key=lambda h: abs(v[h]))
    order = rng.sample(
        [
            "D distance from known samples",
            "S spread of nearby labels",
            "T fraction reached",
        ],
        3,
    )
    msg = (
        "Output only a signed term using + or - and one variable or a product of two distinct variables. Adjust score 4*C (target coverage) to minimize nearest neighbor error. Highest wins. "
        + ", ".join(order)
        + ". "
    )
    ps = {
        a: rule(
            s.query("26b", f"{i}/{a}", msg + n + " Only the signed term.", "note", 16)
        )
        for a, n in dict(
            solo="",
            real=note(1),
            reverse=note(-1),
            crew=f"As mechanic I favor {'higher' if v[j] > 0 else 'lower'} {'DST'[j]}.",
        ).items()
    }
    ps.update(cover="C", search=min(EDITS, key=lambda e: value(e, tr)))
    return dict(i=i, gap=v, plans=ps, loss={a: value(e, test) for a, e in ps.items()})


def run(s):
    x = read("author")
    test = x["test"] + read("delayed")["rows"]
    rs = [trial(s, i, x["train"], test) for i in range(8)]
    return dict(
        metrics={
            a: dict(
                error=avg(t["loss"][a] for t in rs),
                fallback=sum(t["plans"][a] == "C" for t in rs),
            )
            for a in rs[0]["plans"]
        },
        uniform=avg(value(e, test) for e in EDITS),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
