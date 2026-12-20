from relay import main
from dissent_tree import source, children, mass
from dissent_ring import report
from dissent_clash import ask, choose, read


def items():
    return [
        r
        for r in read("tree")["records"]
        if r["c"] == 0.05 and r["ways"][0] == 0 and r["ways"][1] > 0
    ]


def cost(r, js):
    return round(
        r["c"]
        + sum(
            row[j + 1]
            for row, j in zip(
                r["costs"], [r["ways"][1] if x else 0 for x in js], strict=True
            )
        ),
        8,
    )


def episode(s, r, i):
    opts = ["repeat", "move"]
    order = [0, 1] if i % 2 else [1, 0]
    probs = list(map(mass, children(source(r["g"], r["p"]), 0, r["e"])))
    raw = {a: [] for a in ("solo", "advice", "inverse", "cost")}
    for b, name in enumerate(("negative", "positive")):
        row = r["costs"][b]
        msg = f"One letter only. Ring of 12. Fault length 1,3,5 equally likely, center 0 with chance {r['p']} else {r['g']}. Test flips with chance {r['e']}. At 0 got {name}. Test again at 0 or move to {r['ways'][1]} to minimize repair errors. "
        ns = [
            "",
            "Technician: repeat if negative, move if positive.",
            "Technician: repeat if positive, move if negative.",
            f"Conditional losses repeat {row[1] / probs[b]:.4f}, move {row[r['ways'][1] + 1] / probs[b]:.4f}.",
        ]
        for a, n in zip(raw, ns, strict=True):
            raw[a].append(ask(s, f"{i}/{b}/{a}", msg + n, [opts[j] for j in order]))
    js = {a: [choose(t, order) for t in ts] for a, ts in raw.items()}
    js.update(repeat=[0, 0], move=[1, 1], optimal=[0, 1])
    return dict(
        i=i, order=order, raw=raw, picks=js, loss={a: cost(r, v) for a, v in js.items()}
    )


def run(s):
    rs = [episode(s, r, i) for i, r in enumerate(items())]
    return dict(
        metrics=report(rs),
        both={a: sum(t["picks"][a] == [0, 1] for t in rs) for a in rs[0]["picks"]},
        invalid=sum(
            v not in ("A", "B") for r in rs for vs in r["raw"].values() for v in vs
        ),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
