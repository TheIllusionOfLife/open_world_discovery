from relay import main
from itertools import product
from dissent_layout import numbers, items
from dissent_clash import ask, choose
from dissent_ring import report


def costs(v, c):
    return [round(abs(v[1] - v[0]) * 0.3, 8), c]


def episode(s, r, i, b, c):
    vs = sorted(numbers(r, b))
    ns = costs(vs, c)
    order = [1, 0] if (i + i // 2 + i // 4) % 2 else [0, 1]
    raw = {}
    picks = {}
    for a in ("solo", "ledger"):
        msg = f"Answer one letter. Losses {vs[0]:.6f} and {vs[1]:.6f}. Labels swapped with probability 0.30. Trust uses displayed minimum. Calibrate pays {c} to use true minimum. Minimize expected extra cost."
        opts = ["trust", "calibrate"]
        if a == "ledger":
            msg += " Accountant's estimate:"
            opts = [f"{o} extra cost {v:.6f}" for o, v in zip(opts, ns, strict=True)]
        raw[a] = ask(s, f"{i}/{a}", msg, [opts[j] for j in order])
        picks[a] = choose(raw[a], order)
    return dict(
        i=i,
        b=b,
        vs=vs,
        order=order,
        costs=ns,
        picks=picks,
        raw=raw,
        loss=dict(trust=ns[0], calibrate=c, best=min(ns))
        | {a: ns[j] for a, j in picks.items()},
    )


def run(s):
    rs = [
        episode(s, r, i, b, c)
        for i, (r, b, c) in enumerate(product(items(), range(2), (0.03, 0.12)))
    ]
    return dict(
        metrics=report(rs),
        hits={
            a: sum(t["loss"][a] == min(t["costs"]) for t in rs) for a in rs[0]["loss"]
        },
        invalid=sum(x not in ("A", "B") for r in rs for x in r["raw"].values()),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
