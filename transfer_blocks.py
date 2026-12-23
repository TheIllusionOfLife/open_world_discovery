import json
from random import Random
from statistics import mean
from transfer_tag import quality, result
from transfer_selection import interval


def assign(r, k):
    x = [True] * 24 + [False] * 24
    if k == 1:
        r.shuffle(x)
    if k == 2:
        x = [a for _ in range(12) for a in r.sample([True, True, False, False], 4)]
    return x


def trial(i):
    r = Random(f"blocks/{i}")
    noise = [[r.random() for _ in range(48)] for _ in range(2)]

    def contrast(j, k):
        return sum(
            (1 if a else -1)
            * (
                u
                < (quality(0.85 if j == 0 else 0.15) if a else 0.75)
                - 0.36 * (b // 24 == j)
            )
            for b, (a, u) in enumerate(zip(assign(r, k), noise[j]))
        )

    def fit(k):
        d = contrast(0, k) - contrast(1, k)
        return 1 if d > 0 else 0 if d < 0 else 0.5

    return [fit(k) for k in range(3)]


def run():
    v = [trial(i) for i in range(8192)]
    gap = result(0.85)["mix"] - result(0.15)["mix"]
    return dict(
        rows=[
            (
                mean(x),
                result(0.15 + 0.7 * mean(x))["mix"],
                result(0.15 + 0.7 * mean(x))["shift"],
            )
            for x in zip(*v)
        ],
        ci=[interval([gap * (r[2] - r[j]) for r in v]) for j in range(2)],
        solo=result(0.5)["solo"],
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
