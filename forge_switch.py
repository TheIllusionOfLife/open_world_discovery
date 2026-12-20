from relay import main
from itertools import product
from forge_bench import sample, avg
from forge_rival import contexts, form
from forge_author import score

GRID = list(product((0.1, 0.5, 0.9), (1, 5, 15)))


def pay(a, b, p, c):
    return [round(a * p, 6), round(b * (1 - p), 6), c]


def legacy(v):
    ts = "".join(v.replace(",", "").split())[:9].ljust(9)
    return [max(0, "ONT".find(t)) for t in ts]


def costs(h, u, tag):
    def regret(i, j):
        def one(x):
            v = [score(form(i), r) for r in x]
            return 100 * (max(v) - v[max(range(3), key=lambda t: score(form(j), x[t]))])

        return avg(one(x) for x in sample(i, False, tag=tag))

    return regret(u, h), regret(h, u)


def trial(s, h, u):
    a, b = costs(h, u, "switchdev")
    table = [pay(a, b, p, c) for p, c in GRID]
    test_cost = costs(h, u, "switchtest")
    future = [pay(*test_cost, p, c) for p, c in GRID]
    prompt = f"Only 9 letters ONT. Minimize expected cost per case. O old costs {a:.2f} if new, N new costs {b:.2f} if old. Correct choice free. T test pays fee and always correct. Cases (probability new, fee) in order: {GRID}."
    raw = {
        k: s.query("26b", f"{u}/{k}", prompt + n + " Nine letters only.", "note", 32)
        for k, n in dict(
            solo="",
            finance=" Accountant: multiply wrong choice costs by probability of being wrong, then compare to fee.",
            table=f" Costs (O,N,T) per case: {table}",
        ).items()
    }
    ps = {k: legacy(v) for k, v in raw.items()} | dict(
        old=[0] * 9,
        new=[1] * 9,
        test=[2] * 9,
        calc=[t.index(min(t)) for t in table],
        best=[t.index(min(t)) for t in future],
    )
    return dict(
        h=h,
        u=u,
        raw=raw,
        plans=ps,
        fit=table,
        held=future,
        loss={
            a: avg(row[j] for row, j in zip(future, q, strict=True))
            for a, q in ps.items()
        },
    )


def strict(v):
    text = "".join(v.replace(",", "").split())
    return legacy(text) if len(text) == 9 and set(text) <= set("ONT") else None


def parse(v):
    items = v.split()
    if len(items) == 1:
        return strict(v) or [0] * 9
    return [
        ("ONT".index(x) if x in tuple("ONT") else 0) for x in (items + [""] * 9)[:9]
    ]


def single(s, r):
    a, b = costs(r["h"], r["u"], "switchdev")
    out = {}
    for name in ("solo", "table"):
        raw = []
        for i, (p, c) in enumerate(GRID):
            text = f"One letter only. Chance of new {p}. Minimize cost. A old costs {a:.3f} only if new. B new costs {b:.3f} only if old. C test pays {c} and always succeeds."
            if name == "table":
                x, y, z = r["fit"][i]
                text = f"One letter only. Minimize expected cost. A old {x:.4f}. B new {y:.4f}. C test {z:.4f}."
            raw.append(
                s.query(
                    "26b",
                    f"cell/{r['u']}/{i}/{name}",
                    text + " A B or C only.",
                    "note",
                    8,
                )
            )
        out[name] = dict(
            raw=raw,
            error=avg(
                t["ABC".index(v) if v in tuple("ABC") else 0]
                for t, v in zip(r["held"], raw, strict=True)
            ),
            bad=sum(v not in tuple("ABC") for v in raw),
        )
    return out


def run(s):
    rs = [trial(s, h, u) for h, u in contexts()]
    cells = [single(s, r) for r in rs]
    return dict(
        corrected={
            k: avg(
                row[j]
                for r in rs
                for row, j in zip(r["held"], parse(r["raw"][k]), strict=True)
            )
            for k in rs[0]["raw"]
        },
        valid=sum(strict(v) is not None for r in rs for v in r["raw"].values()),
        follow={
            a: dict(
                error=avg(t[a]["error"] for t in cells),
                bad=sum(t[a]["bad"] for t in cells),
            )
            for a in cells[0]
        },
        cells=cells,
        legacy_metrics={a: avg(r["loss"][a] for r in rs) for a in rs[0]["loss"]},
        legacy_wins=sum(r["loss"]["finance"] < r["loss"]["solo"] for r in rs),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
