import json
from functools import cache
from statistics import mean
from transfer_reference import Random, maps, practice, preferred, report, interval


def cost(n, m):
    return (n + 1) * 32 + m * 24


def optimal(n):
    @cache
    def v(w, d):
        if not d:
            return max(w)

        def child(i, hi, lo):
            return tuple(sorted(x * (hi if j == i else lo) for j, x in enumerate(w)))

        return max(
            v(child(i, 18, 11), d - 1) + v(child(i, 2, 9), d - 1) for i in range(4)
        )

    return 0.55 + 0.35 * v((1,) * 4, n) / (4 * 20**n)


def community(i, seed="community"):
    r = Random(f"{seed}/{i}")
    base = [r.getrandbits(8) for _ in range(4)]

    def read(j):
        return base[j] ^ sum((r.random() < 0.1) << k for k in range(8))

    source = list(map(read, range(4)))
    receivers = []
    for _ in range(8):
        p = r.sample(range(4), 4)
        receivers.append((p, maps(source, list(map(read, p)))))
    tasks = []
    for _ in range(12):
        g = r.randrange(4)
        q = [0.9 if j == g else 0.55 for j in range(4)]
        tasks.append((q, preferred(practice(r, q, 6))))
    return receivers, tasks


def balanced(q, r, n):
    counts = [n // 4] * 4
    for j in r.sample(range(4), n % 4):
        counts[j] += 1
    trials = [[r.random() < p for _ in range(c)] for c, p in zip(counts, q)]
    return q[max(r.sample(range(4), 4), key=lambda j: sum(trials[j]) / counts[j])]


def grid(i, n, m):
    receivers, tasks = community(i)
    r = Random(f"balanced/{i}/{n}/{m}")
    shared = []
    solo = []
    extra = set(r.sample(range(n * m), cost(n, m) % (n * m)))
    for p, ps in receivers[:n]:
        for q, a in tasks[:m]:
            shared.append(mean(q[p[t[a]]] for t in ps))
            solo.append(
                balanced(
                    [q[x] for x in p],
                    r,
                    cost(n, m) // (n * m) + int(len(solo) in extra),
                )
            )
    return dict(shared=mean(shared), solo=mean(solo))


REPEAT = range(10000, 14096)


def run(n, m, ids):
    v = [grid(i, n, m) for i in ids]
    out = report(v)
    if (n, m) == (8, 12):
        p = optimal(6)
        out.update(optimal=p * 100, ci=interval([x["shared"] - p for x in v]))
    return out


if __name__ == "__main__":
    print(
        json.dumps(
            {
                label: {
                    f"{n}x{m}": run(n, m, ids) for n, m in [(8, 12), (1, 12), (8, 1)]
                }
                for label, ids in [("primary", range(256)), ("replication", REPEAT)]
            },
            indent=2,
        )
    )
