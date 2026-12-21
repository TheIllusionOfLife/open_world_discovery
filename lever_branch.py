import json
from itertools import product
from random import Random
from muse_menus import avg, ROOT
from functools import cache

EDGE = "01011010"
VOTE = "00010111"
DOMAINS = {"edge": EDGE, "vote": VOTE}
STATES = tuple(product(range(2), range(8), range(8)))
KEYS = "GLR"
TREES = [a + b + c for a in KEYS for b in KEYS for c in KEYS if a not in (b, c)]


def read(name):
    x = json.loads((ROOT / f"lever_{name}.json").read_text())
    return x.get("result", x)


def world(stage, i):
    rng = Random(f"lever/{stage}/{i}")
    return [rng.randint(1, 4) for _ in STATES]


def label(t, s):
    return int(t[s[1 + s[0]]])


def observe(table, s, k):
    return s[0] if k == "G" else int(table[s[KEYS.index(k)]])


@cache
def codes(t, tree, table):
    z = []
    for s in STATES:
        a = observe(table, s, tree[0])
        b = observe(table, s, tree[1 + a])
        z.append(4 * a + 2 * b + label(t, s))
    return z


def cost(w, t, tree, table=None):
    cells = [0] * 8
    for j, v in zip(codes(t, tree, table or t), w, strict=True):
        cells[j] += v
    return sum(min(a, b) for a, b in zip(cells[::2], cells[1::2])) / sum(w)


def bench(w, t):
    losses = {p: cost(w, t, p) for p in TREES}

    def first(k):
        cells = [0] * 4
        for s, v in zip(STATES, w):
            cells[2 * observe(t, s, k) + label(t, s)] += v
        return abs(sum(cells[:2]) - sum(cells[2:])), min(cells[:2]) + min(cells[2:])

    stats = {k: first(k) for k in KEYS}

    def heuristic(j):
        root = min(KEYS, key=lambda k: stats[k][j])
        return min(v for p, v in losses.items() if p[0] == root)

    return dict(
        fixed=min(v for p, v in losses.items() if p[1] == p[2]),
        adaptive=min(losses.values()),
        balance=heuristic(0),
        greedy=heuristic(1),
    )


def means(rows):
    return {k: avg(z[k] for z in rows) for k in rows[0]}


def run():
    rows = {
        k: [bench(world("branch", i), t) for i in range(64)] for k, t in DOMAINS.items()
    }
    return dict(metrics={k: means(v) for k, v in rows.items()}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
