import json
from collections import defaultdict
from transfer_tag import quality, win, result


def diffs(a, b, common, n):
    joint = min(a, b) if common else a * b
    d = {0: 1}
    for _ in range(n):
        e = defaultdict(float)
        for i, p in d.items():
            for j, x in [(1, a - joint), (-1, b - joint), (0, 1 - a - b + 2 * joint)]:
                e[i + j] += p * x
        d = e
    return d


def orient(a, b, c, d, common, n):
    return sum(
        p * q * (1 if i > j else 0.5 if i == j else 0)
        for i, p in diffs(a, b, common, n).items()
        for j, q in diffs(c, d, common, n).items()
    )


def run():
    p, q = quality(0.85) - 0.2, quality(0.15)

    def row(w):
        r = result(0.15 + 0.7 * w)
        return [w, r["mix"], r["shift"]]

    return dict(
        raw=row(win(p, q, 48)),
        matched=row(orient(p, 0.55, q, 0.75, True, 24)),
        independent=row(orient(p, 0.55, q, 0.75, False, 24)),
        random=row(0.5),
        solo=result(0.5)["solo"],
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
