from relay import main
from itertools import product
from dissent_tree import source, children, mass
from dissent_retest import items, cost
from dissent_ring import report
from dissent_clash import ask, choose


def numbers(r, b):
    z = mass(children(source(r["g"], r["p"]), 0, r["e"])[b])
    return [r["costs"][b][j + 1] / z for j in (0, r["ways"][1])]


def format_case(r, b, long, inline):
    text = "One letter only. "
    if long:
        text += f"Ring of 12. Fault length 1,3,5 equally likely, center 0 with chance {r['p']} else {r['g']}. Test flips with chance {r['e']}. At 0 got {['negative', 'positive'][b]}. Test again at 0 or move to {r['ways'][1]}. "
    opts = ["repeat", "move"]
    detail = [f"{a} loss {v:.4f}" for a, v in zip(opts, numbers(r, b), strict=True)]
    if not inline:
        text += "; ".join(detail) + ". "
    return text + "Choose lower loss.", detail if inline else opts


def episode(s, r, i):
    order = [1, 0] if i % 2 else [0, 1]
    raw = {}
    js = {}
    for long, inline in product((False, True), repeat=2):
        a = ("long" if long else "short") + ("_inline" if inline else "_separate")
        raw[a] = []
        for b in (0, 1):
            msg, opts = format_case(r, b, long, inline)
            raw[a].append(ask(s, f"{i}/{a}/{b}", msg, [opts[j] for j in order]))
        js[a] = [choose(ans, order) for ans in raw[a]]
    return dict(
        i=i,
        order=order,
        picks=js,
        raw=raw,
        loss={a: cost(r, v) for a, v in js.items()}
        | dict(best=cost(r, [0, 1]), move=cost(r, [1, 1])),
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
