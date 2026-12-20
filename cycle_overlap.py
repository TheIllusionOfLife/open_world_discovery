import json
from itertools import product
from functools import cache


@cache
def distribution(n):
    # Likelihood under reliable L and R for each possible (action, success).
    likelihoods = [(0.5, 0.25), (0, 0.25), (0.25, 0.5), (0.25, 0)]
    out = []
    for events in product(likelihoods, repeat=n):
        a = b = 0.5
        for x, y in events:
            a *= x
            b *= y
        if a + b:
            out.append((a + b, a / (a + b)))
    return out


def optimal(n, m):
    fixed = adaptive = 0
    for (p, x), (q, y) in product(distribution(n), distribution(m)):
        z = (x + y) / 2
        fixed += p * q * (0.5 + 0.5 * max(z, 1 - z))
        adaptive += p * q * (0.5 + 0.25 * (max(x, 1 - x) + max(y, 1 - y)))
    return dict(unique=n + m, fixed=fixed, adaptive=adaptive, benefit=adaptive - fixed)


def run():
    return [optimal(2 + k, k) for k in range(4)]


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
