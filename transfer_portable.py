import json
from random import Random
from statistics import mean
from transfer_access import report


def lab(i):
    r = Random(f"portable/{i}")
    good = r.randrange(3)
    q = [0.85 if x // 4 == good else 0.55 for x in range(12)]
    src = [sum(r.random() < p for _ in range(2)) for p in q]
    rank = r.sample(range(12), 12)
    rank.sort(key=src.__getitem__, reverse=True)
    top = rank[0]
    family = max(r.sample(range(3), 3), key=lambda c: sum(src[4 * c : 4 * c + 4]))
    a = [top if c == top // 4 else 4 * c + r.randrange(4) for c in range(3)]
    a.append(r.choice([x for x in range(12) if x not in a]))
    b = a.copy()
    b[top // 4] = r.choice([x for x in range(12) if x not in a and x // 4 == top // 4])
    trials = [[r.random() for _ in range(6)] for _ in a]
    hits = [sum(v < q[x] for v in vs) for x, vs in zip(a, trials)]
    solo = max(r.sample(range(4), 4), key=hits.__getitem__)
    return top, (a, b), rank, family, q, solo


def study(i, j):
    top, menus, rank, fam, q, solo = lab(i)
    m = menus[j]
    return dict(
        identity=q[top] if top in m else mean(q[x] for x in m),
        family=q[fam * 4],
        ranking=q[min(m, key=rank.index)],
        solo=q[m[solo]],
    )


if __name__ == "__main__":
    print(
        json.dumps(
            [report([study(i, j) for i in range(512)]) for j in (0, 1)], indent=2
        )
    )
