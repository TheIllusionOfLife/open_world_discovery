import json
from random import Random
from statistics import mean, stdev
from transfer_access import report


def lab(i, split="selection"):
    r = Random(f"{split}/{i}")
    good = r.randrange(3)
    q = [0.85 if j == good else 0.55 for j in range(3)]

    def sample(n):
        x = [(j, int(r.random() < p)) for j, p in enumerate(q) for _ in range(n)]
        r.shuffle(x)
        return x

    return q, sample(2), sample(8)


def publish(p):
    return sorted(p, key=lambda z: -z[1])[:12]


def choose(q, s):
    return mean(v for x, v in zip(s, q) if x == max(s))


def utility(q, rows):
    def value(j):
        ys = [y for x, y in rows if x == j]
        return (1 + sum(ys)) / (2 + len(ys))

    return choose(q, [value(j) for j in range(3)])


def sample(i):
    q, a, p = lab(i)
    return {
        k: utility(q, a + log)
        for k, log in dict(success=publish(p), random=p[:12], ignore=[], solo=p).items()
    }


def interval(d):
    h = 1.96 * stdev(d) / len(d) ** 0.5
    return [round(100 * (mean(d) + x * h), 4) for x in (-1, 1)]


if __name__ == "__main__":
    rows = [sample(i) for i in range(4096)]
    print(
        json.dumps(
            dict(
                accuracy=report(rows),
                paired95=interval([r["success"] - r["random"] for r in rows]),
            ),
            indent=2,
        )
    )
