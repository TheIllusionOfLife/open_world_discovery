import json
from math import comb
from statistics import mean
from transfer_community import community, optimal, interval


def score(choice, best, rotation):
    return 0.9 if choice == (best + rotation) % 4 else 0.55


def compare(receivers, tasks):
    # Mean utility is linear over assignments. Marginalize the rotation
    # outside each lab's task mean to keep the same shift across tasks.
    def lab(p, ps, delta):
        return mean(score(p[t[a]], q.index(0.9), delta) for q, a in tasks for t in ps)

    ordinary = mean(lab(p, ps, 0) for p, ps in receivers)
    exceptional = mean(lab(p, ps, d) for p, ps in receivers for d in (1, 2, 3))

    def ideal(d):
        return mean(score(a, q.index(0.9), d) for q, a in tasks)

    return dict(
        ordinary=ordinary,
        exception=exceptional,
        one=(7 * ordinary + exceptional) / 8,
        two=(3 * ordinary + exceptional) / 4,
        ideal_two=(3 * ideal(0) + mean(map(ideal, [1, 2, 3]))) / 4,
    )


def exact_hit(n):
    def pmf(p, k):
        return comb(n, k) * p**k * (1 - p) ** (n - k)

    # Lower index peers must score strictly below the best sensor.
    return sum(
        pmf(0.9, k)
        * sum(pmf(0.55, i) for i in range(k)) ** g
        * sum(pmf(0.55, i) for i in range(k + 1)) ** (3 - g)
        / 4
        for k in range(n + 1)
        for g in range(4)
    )


def run():
    v = [compare(*community(i, "discord")) for i in range(2048)]
    solo = optimal(6)
    u = {k: mean(r[k] for r in v) for k in v[0]}
    return dict(
        solo=100 * solo,
        exact_ideal_two=100
        * (0.55 + 0.35 * (0.75 * exact_hit(6) + 0.25 * (1 - exact_hit(6)) / 3)),
        accuracy={k: round(x * 100, 4) for k, x in u.items()},
        break_even=(u["ordinary"] - solo) / (u["ordinary"] - u["exception"]),
        vs_solo95={k: interval([r[k] - solo for r in v]) for k in u},
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
