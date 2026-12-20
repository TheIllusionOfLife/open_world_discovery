import json
from forge_author import read, DEV, avg, value, loss
from forge_offset import gap, EDITS


def data():
    x = read("author")
    return x["train"] + x["test"] + read("delayed")["rows"]


def partition(rs, k, p):
    return [r for r in rs if r["k"] != k and r["p"] != p], [
        r for r in rs if r["k"] == k and r["p"] == p
    ]


def parts(vs):
    return [avg(max(0, -v) for v in vs), avg(max(0, v) for v in vs)]


def propose(v):
    if not any(v):
        return "C"
    j = max(range(3), key=lambda i: abs(v[i]))
    return "4*C" + ("+" if v[j] > 0 else "-") + "DST"[j]


def best(rs, es):
    return min(es, key=lambda e: value(e, rs))


def eligible(rs):
    pools = [[t for t in rs if t["k"] == k] for k in sorted({r["k"] for r in rs})]
    return ["C"] + [e for e in EDITS if all(value(e, t) < value("C", t) for t in pools)]


def trial(rs, k, p):
    tr, te = partition(rs, k, p)
    v = gap(tr)
    miss = [r for r in tr if loss("C", r) > min(r["e"])]
    es = ["C", *EDITS]
    plans = dict(
        cover="C",
        hint=propose(v),
        reverse=propose([-x for x in v]),
        miss=best(miss, es),
        all=best(tr, es),
        safe=best(tr, eligible(tr)),
    )
    return dict(
        k=k,
        p=p,
        plans=plans,
        loss={a: value(e, te) for a, e in plans.items()},
        parts={
            a: parts([loss(e, r) - loss("C", r) for r in te]) for a, e in plans.items()
        },
    )


def run():
    rs = data()
    rows = [trial(rs, k, p) for k in DEV for p in range(1, 5)]
    return dict(
        metrics={
            a: dict(
                error=avg(t["loss"][a] for t in rows),
                by={k: avg(t["loss"][a] for t in rows if t["k"] == k) for k in DEV},
                balance=list(map(avg, zip(*(r["parts"][a] for r in rows)))),
            )
            for a in rows[0]["plans"]
        },
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
