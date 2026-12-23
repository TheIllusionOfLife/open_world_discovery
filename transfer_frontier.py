from functools import cache
from random import Random
from statistics import mean
from transfer_selection import interval
from transfer_reference import preferred, practice

import json
from transfer_posterior import accuracy, solve, optimal, D, P


def choose(w, k):
    return plan(tuple(w), k)


@cache
def plan(w, k):
    if not k:
        return max(enumerate(w), key=lambda x: x[1])
    return max(
        ((a, sum(plan(child(w, a, b), k - 1)[1] for b in (0, 1))) for a in range(4)),
        key=lambda x: x[1],
    )


def child(w, a, b):
    return tuple(
        x * (18 if a == i else 11) if b else x * (2 if a == i else 9)
        for i, x in enumerate(w)
    )


def canonical(local, hint):
    return (local - hint) % 4


def holdout(align=False):
    r = Random("frontier")

    def trial(s):
        g = r.randrange(4)
        order = r.sample(range(4), 4)
        hint = order[
            preferred(practice(r, [0.9 if i == g else 0.55 for i in order], 6))
        ]
        local = (g + r.randrange(1, 4)) % 4 if s else g

        if align:
            local = canonical(local, hint)
            hint = 0

        def pick(w, k):
            while k:
                a = choose(w, k)[0]
                w = child(w, a, r.random() < (0.9 if a == local else 0.55))
                k -= 1
            return choose(w, 0)[0]

        p = (P + 2 * D) / 3
        j = pick([p if i == hint else (1 - p) / 3 for i in range(4)], 4)
        a = pick([1] * 4, 6)
        noise = r.random()
        return int(noise < (0.9 if j == local else 0.55)) - int(
            noise < (0.9 if a == local else 0.55)
        )

    normal = [trial(False) for _ in range(30000)]
    shifted = [trial(True) for _ in range(30000)]
    return {
        name: (mean(v) * 100, interval(v))
        for name, v in [
            ("shifted", shifted),
            ("pooled", [(3 * a + b) / 4 for a, b in zip(normal, shifted)]),
        ]
    }


def point(w):
    v = solve((P + w * D) / (1 + w), 4)
    return accuracy(v, P), accuracy(v, D)


def mix(a, b, floor):
    return a[0] + (floor - a[1]) * (b[0] - a[0]) / (b[1] - a[1])


def run():
    goal = optimal(6) + 0.01
    floor = optimal(6) - 0.03

    def bound(i):
        a, b = point(i / 100)
        return a + i / 100 * (b - floor)

    k = min(range(201), key=bound)
    pts = [point(i / 100) for i in range(201)]
    witness = max(
        [a for a, b in pts if b >= floor]
        + [mix(x, y, floor) for x in pts for y in pts if x[1] < floor < y[1]],
        default=None,
    )
    return dict(
        physical=holdout(),
        canonical=holdout(True),
        goal=goal,
        floor=floor,
        weight=k / 100,
        support=point(k / 100),
        upper=bound(k),
        feasible_lower=witness,
        max_shifted=accuracy(solve(D, 4), D),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
