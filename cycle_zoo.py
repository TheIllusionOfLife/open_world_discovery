import json
from hashlib import sha256
from pathlib import Path
from itertools import permutations
from operator import itemgetter
from statistics import mean
from cycle_compile import TABLES


def split():
    data = (Path(__file__).parent / "evidence/zoo.data").read_bytes()
    if (
        sha256(data).hexdigest()
        != "cddc71c26ab9bc82795b8f4ff114cade41885d92720c6af29ffb69bcf73f0315"
    ):
        raise ValueError("unexpected Zoo data")
    train, test = [], []
    for line in data.decode().splitlines():
        name, *cells = line.split(",")
        x = tuple(map(int, cells[:12] + cells[13:16]))
        dest = test if int(sha256(name.encode()).hexdigest(), 16) % 4 == 0 else train
        dest.append((name, x))
    return train, test


def tasks():
    for s, lhs, r, y in permutations(range(15), 4):
        if lhs < r:
            yield s, lhs, r, y


def project(rows, t):
    take = itemgetter(*t)
    return [take(x) for name, x in rows]


def counts(rows):
    left = [0, 0]
    right = [0, 0]
    for b, lhs, r, y in rows:
        left[b] += lhs == y
        right[b] += r == y
    return [a + b for a in (left[0], right[0]) for b in (left[1], right[1])]


def select(scores):
    return tuple(
        max(menu, key=lambda p: scores[TABLES.index(p)])
        for menu in [("LL", "RR"), TABLES]
    )


def measure(a, b):
    fixed, adaptive = select(counts(a))
    score = dict(zip(TABLES, counts(b), strict=True))
    majority = int(2 * sum(x[-1] for x in a) > len(a))
    correct = sum(x[-1] == majority for x in b)
    return dict(
        fixed=score[fixed] / len(b),
        adaptive=score[adaptive] / len(b),
        majority=correct / len(b),
        oracle_fixed=max(score["LL"], score["RR"]) / len(b),
        oracle=max(score.values()) / len(b),
        branched=fixed != adaptive,
    )


def run():
    a, b = split()
    scores = [measure(project(a, t), project(b, t)) for t in tasks()]
    return dict(
        train=len(a),
        test=len(b),
        tasks=len(scores),
        **{k: mean(r[k] for r in scores) for k in scores[0]},
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
