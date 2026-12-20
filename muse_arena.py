import json
from random import Random
from itertools import product
from muse_menus import avg
from muse_value import cut

POLICIES = ["".join(z) for z in product("BVR", repeat=2)]
IDS = tuple(range(8))


def world(stage, i, n=3):
    r = Random(f"arena/{stage}/{i}/{n}")
    while True:
        cols = []
        for x in r.sample(range(1, 128), 8 + n):
            c = f"{x:08b}"
            cols.append(c if r.randrange(2) else c.translate(str.maketrans("01", "10")))
        m = cols[:8]
        if len(set(zip(*m))) == 8:
            return m, cols[8:]


def mistakes(y, ids):
    return sum(
        min(t, len(ids) - t) for col in y if (t := sum(col[j] == "1" for j in ids))
    )


def risk(m, y, ids, q):
    return sum(mistakes(y, z) for z in cut(ids, m[q]))


def pick(m, y, ids, avail, rule):
    def key(q):
        n = min(map(len, cut(ids, m[q])))
        if rule == "B":
            return -n
        if rule == "V":
            return risk(m, y, ids, q)
        if rule == "R":
            return n or 100
        raise ValueError(rule)

    return min(avail, key=key)


def play(m, y, p, adaptive=True):
    a = pick(m, y, IDS, IDS, p[0])
    avail = [j for j in IDS if j != a]
    return [
        (z, pick(m, y, z if adaptive else IDS, avail, p[1])) for z in cut(IDS, m[a])
    ]


def cost(m, y, p, adaptive=True):
    return (
        100 * sum(risk(m, y, z, q) for z, q in play(m, y, p, adaptive)) / (8 * len(y))
    )


def oracle(m, y):
    def design(a):
        es = [[risk(m, y, z, q) for q in IDS if q != a] for z in cut(IDS, m[a])]
        return min(map(sum, zip(*es))), sum(map(min, es))

    return [100 * min(t) / (8 * len(y)) for t in zip(*(design(a) for a in IDS))]


def bench(stage, i, n):
    m, y = world(stage, i, n)
    f, a = oracle(m, y)
    return dict(fixed=f, adaptive=a, **{p: cost(m, y, p) for p in POLICIES})


def run():
    rows = {n: [bench("design", i, n) for i in range(128)] for n in [1, 3, 12]}
    return dict(
        metrics={
            n: {a: avg(r[a] for r in rs) for a in rs[0]} for n, rs in rows.items()
        },
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
