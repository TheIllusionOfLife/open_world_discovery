import json
from random import Random
from dissent_field import split, group, near, ds, DEV, avg
from dissent_clash import case


def pool(t):
    k = t["k"]
    source = split(k)[t["part"]]
    ids = list(range(len(source)))
    Random(f"focus/{k}/{t['part']}/{t['i']}").shuffle(ids)
    ids = list({group(k, source[i]): i for i in ids}.values())
    return ids[::2], ids[1::2]


def select(e):
    a, b = map(sum, zip(*e))
    return int(a >= b)


def order(ids, gaps, m):
    return (
        ids
        if m == "random"
        else sorted(ids, key=lambda j: gaps[j], reverse=m == "high")
    )


def episode(k, p, i):
    t = case(k, p, 300 + i * 100)
    src = split(k)[0]
    val, test = pool(t)

    def pred(a, b):
        return sum(src[j][-1] for j in near(a, t["base"] + b, 3)) / 3

    gaps = []
    err = []
    for v, x in zip(ds(k, p), split(k)[p], strict=True):
        y = [pred(v, t["batches"][j]) for j in t["ids"]]
        gaps.append(abs(y[0] - y[1]))
        err.append([abs(x[-1] - u) for u in [*y, pred(v, [])]])
    a, b, c = map(sum, zip(*(err[j] for j in test)))
    pair = [round(100 * x / c, 6) for x in [a, b]]
    picks = {}
    for m in ["high", "low", "random"]:
        ids = order(val, gaps, m)
        for n in (1, 2, 4, 8):
            picks[m + str(n)] = select([err[j][:2] for j in ids[:n]])
    return dict(k=k, i=t["i"], p=p, pair=pair, picks=picks, val=val, test=test)


def report(rs):
    base = avg(t["pair"][1] for t in rs)
    out = dict(cover=base, oracle=avg(min(t["pair"]) for t in rs))
    for a in rs[0]["picks"]:
        e = [t["pair"][t["picks"][a]] for t in rs]
        out[a] = dict(
            error=avg(e),
            switch=sum(t["picks"][a] == 0 for t in rs),
            harm=sum(v > t["pair"][1] for t, v in zip(rs, e, strict=True)),
            price=round((base - avg(e)) / (3 + int(a[-1])), 6),
        )
    return out


def run():
    rows = {k: [episode(k, p, i) for p in range(1, 5) for i in range(16)] for k in DEV}
    return dict(
        metrics={k: report(rs) for k, rs in rows.items()}
        | dict(all=report(sum(rows.values(), []))),
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
