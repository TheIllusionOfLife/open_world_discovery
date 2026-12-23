import json
from itertools import permutations
from random import Random
from statistics import mean
from transfer_selection import report, interval

PERMS = list(permutations(range(4)))


def maps(a, b):
    dist = [[(x ^ y).bit_count() for y in b] for x in a]
    costs = [sum(dist[i][k] for i, k in enumerate(m)) for m in PERMS]
    best = min(costs)
    return [m for m, c in zip(PERMS, costs) if c == best]


def refs(r, noise=0.1, n=8):
    p = r.sample(range(4), 4)
    q = r.sample(range(4), 4)
    base = [r.getrandbits(n) for _ in p]

    def read(i):
        return base[i] ^ sum((r.random() < noise) << k for k in range(n))

    return list(map(read, p)), list(map(read, q)), [q.index(i) for i in p]


def preferred(trials):
    return max(range(len(trials)), key=lambda i: sum(trials[i]))


def practice(r, q, n):
    return [[r.random() < v for _ in range(n)] for v in q]


def study(i):
    r = Random(f"reference/{i}")
    a, b, m = refs(r)
    g = r.randrange(4)
    q = [0.90 if i == g else 0.55 for i in range(4)]
    s = preferred(practice(r, [q[j] for j in m], 6))

    def acc(ps):
        return mean(q[p[s]] for p in ps)

    ps = maps(a, b)
    return dict(
        alignment=mean(p[s] == m[s] for p in ps),
        shared=acc(ps),
        literal=q[s],
        known=q[m[s]],
        sham=acc(maps(a, [r.getrandbits(8) for _ in b])),
        solo=q[preferred(practice(r, q, 22))],
    )


if __name__ == "__main__":
    rows = [study(i) for i in range(4096)]
    v = report(rows)
    print(
        json.dumps(
            dict(
                accuracy=v,
                closure=(v["shared"] - v["literal"]) / (v["known"] - v["literal"]),
                paired95=interval([r["shared"] - r["sham"] for r in rows]),
            ),
            indent=2,
        )
    )
