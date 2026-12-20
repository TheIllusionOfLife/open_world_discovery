import json
from muse_arena import avg, cost, world, POLICIES
from muse_menus import read
from muse_session import MODELS
from muse_coach import ARMS


def bundle():
    rs = read("coach")["records"]
    out = []
    for m in MODELS:
        for i in range(3):
            z = {r["a"]: r for r in rs if r["m"] == m and r["i"] == i}
            assert set(z) == set(ARMS)
            out.append(
                dict(
                    model=m,
                    i=i,
                    plans=dict(
                        reset="BB",
                        initial=z["solo"]["old"],
                        **{a: r["plan"] for a, r in z.items()},
                    ),
                    valid={a: r["valid"] for a, r in z.items()},
                )
            )
    return out


def table(i):
    m, y = world("carry", i)
    return {p: [cost(m, y, p, t) for t in (True, False)] for p in POLICIES}


def summary(ps, vals):
    def stats(a):
        v, u = map(avg, zip(*(vals[r["plans"][a]] for r in ps)))
        return dict(
            loss=v, adaptive_gain=round(u - v, 6), vs_reset=round(vals["BB"][0] - v, 6)
        )

    return {a: stats(a) for a in ps[0]["plans"]}


def run():
    ps = bundle()
    rows = list(map(table, range(256)))
    v = {p: list(map(avg, zip(*(r[p] for r in rows)))) for p in POLICIES}

    def s(rs):
        return summary(rs, v)

    def gap(z):
        return round(z["fixed"]["loss"] - z["personal"]["loss"], 6)

    return dict(
        metrics={m: s([r for r in ps if r["model"] == m]) for m in MODELS}
        | dict(all=s(ps)),
        loo=[gap(s(ps[:j] + ps[j + 1 :])) for j in range(6)],
        values=v,
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
