import json
from math import comb
from transfer_marker import result, H, D


def win(p, q, n):
    def mass(x, k):
        return comb(n, k) * x**k * (1 - x) ** (n - k)

    return sum(
        mass(p, i) * mass(q, j) * (1 if i > j else 0.5 if i == j else 0)
        for i in range(n + 1)
        for j in range(n + 1)
    )


def quality(m):
    return 0.55 + 0.35 * (3 * m * H + (1 - m) * D) / (1 + 2 * m)


def run():
    p, q = quality(0.85), quality(0.15)
    w = win(p, q, 24)
    return dict(
        p=p,
        q=q,
        learn=w,
        trained=result(0.15 + 0.7 * w),
        random=result(0.5),
        known=result(0.85),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
