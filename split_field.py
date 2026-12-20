import json
from dissent_field import DEV, split
from split_pair import avg
from functools import cache
from random import Random
from statistics import median
from itertools import combinations


def bits(v):
    return sum(int(t) << j for j, t in enumerate(v))


@cache
def basis(d):
    n = 1 << d
    all_on = (1 << n) - 1
    cols = [bits((i >> j) & 1 for i in range(n)) for j in range(d)]
    signs = [[a, a ^ all_on] for a in cols]
    return [
        0,
        all_on,
        *sum(signs, []),
        *(u & v for a, b in combinations(signs, 2) for u in a for v in b),
    ]


def vote(vs, n):
    return bits(2 * sum((v >> i) & 1 for v in vs) > len(vs) for i in range(n))


def describe(base, pool, target, d):
    def cost(v):
        return sum((v >> x & 1) != y for x, y in base)

    losses = {v: cost(v) for v in basis(d)}

    def winners(e):
        z = min(e.values())
        return [v for v, w in e.items() if w == z]

    @cache
    def pred(vs):
        q = vote(vs, 1 << d)
        return bits(q >> x & 1 for x in target)

    current = winners(losses)
    before = pred(tuple(current))
    rows = []
    ys = []
    for x in pool:
        pair = [
            pred(
                tuple(winners({v: e + int(v >> x & 1 != b) for v, e in losses.items()}))
            )
            for b in (0, 1)
        ]
        ys.append(pair)
        p = sum(v >> x & 1 for v in current) / len(current)
        rows.append(
            [
                round(2 * min(p, 1 - p), 6),
                round((pair[0] ^ pair[1]).bit_count() / len(target), 6),
                min((x ^ u).bit_count() for u, _ in base) / d,
                round(max((before ^ v).bit_count() for v in pair) / len(target), 6),
            ]
        )
    return dict(before=before, x=rows, pred=ys, committee=len(current))


@cache
def data(k, p):
    src = split(k)[0]
    cuts = [median(a) for a in zip(*src)][:-1]

    def encode(row):
        return bits(u > t for u, t in zip(row, cuts)), row[-1]

    return len(cuts), list(map(encode, src)), list(map(encode, split(k)[p]))


def trial(dataset, seed):
    d, src, test = dataset
    ids = Random(seed).sample(range(len(src)), 20)
    cut = median(src[j][1] for j in ids[:8])
    base = [(src[j][0], int(src[j][1] > cut)) for j in ids[:8]]
    pool = [src[j][0] for j in ids[8:]]
    target = [x for x, _ in test]
    z = describe(base, pool, target, d)
    truth = bits(y > cut for _, y in test)

    def loss(v):
        return round(100 * (v ^ truth).bit_count() / len(test), 6)

    return dict(
        ids=ids,
        cut=cut,
        committee=z["committee"],
        x=z["x"],
        before=loss(z["before"]),
        loss=[
            loss(v[int(src[j][1] > cut)])
            for j, v in zip(ids[8:], z["pred"], strict=True)
        ],
    )


def draw(k, p, i):
    return trial(data(k, p), f"split/{k}/{p}/{i}")


def result(r, j):
    if j == "none":
        return r["before"]
    if j == "oracle":
        return min(r["loss"])
    if j == "random":
        return avg(r["loss"])
    s = [u[j] for u in r["x"]]
    return avg(t for t, v in zip(r["loss"], s) if v == max(s))


def run():
    rows = {k: [draw(k, 1, i) for i in range(48)] for k in DEV}
    return dict(
        metrics={
            k: {
                str(j): avg(result(r, j) for r in rs)
                for j in ["none", "random", 0, 1, 2, "oracle"]
            }
            for k, rs in rows.items()
        },
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
