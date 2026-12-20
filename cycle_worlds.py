import json
from itertools import product
from statistics import mean
from cycle_baselines import hits, bounds

WORLDS = {"direct": ((1, 2), 0), "crossed": ((3, 1), 1)}


def world(f):
    weights, flip = WORLDS[f]
    rows = []
    for r, s, n in product(range(2), repeat=3):
        a, b = (n, s) if r ^ flip else (s, n)
        rows += [f"{r}{a}{b}{s}{s ^ r}"] * weights[r]
    return rows


def best(values):
    return [k for k, v in values.items() if v == max(values.values())]


def control(rows, mode):
    if mode not in ("split", "greedy"):
        raise ValueError(mode)

    def choose(group, actions):
        return best(
            {
                j: -abs(sum(1 if r[j] == "1" else -1 for r in group))
                if mode == "split"
                else hits(group, j, j, j)
                for j in actions
            }
        )

    def after(i):
        total = 0
        for b in "01":
            group = [r for r in rows if r[i] == b]
            if group:
                total += mean(
                    hits(group, j, j, j)
                    for j in choose(group, [k for k in range(3) if k != i])
                )
        return total

    return mean(after(i) for i in choose(rows, range(3))) / (
        len(rows) * (len(rows[0]) - 3)
    )


def run():
    out = {}
    for f in WORLDS:
        rows = world(f)
        v = bounds(rows) | {m: control(rows, m) for m in ("split", "greedy")}
        out[f] = v | dict(
            passed=all(
                v["adaptive"] - v[m] >= delta
                for m, delta in [("fixed", 0.05), ("split", 0.03), ("greedy", 0.03)]
            )
        )
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
