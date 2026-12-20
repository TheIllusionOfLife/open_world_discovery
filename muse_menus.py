import json
from random import Random
from itertools import combinations
from statistics import mean
from functools import cache
from pathlib import Path
from calibration import cases, LABELS, split

ROOT = Path(__file__).parent / "evidence"


def read(k):
    z = json.loads((ROOT / f"muse_{k}.json").read_text())
    return z.get("result", z)


def avg(xs):
    return round(mean(xs), 7)


def signature(m):
    return tuple(
        sorted(
            sum(a != b for a, b in zip(u, v))
            for u, v in combinations(zip(*m.values()), 2)
        )
    )


def best(m):
    return max(m, key=lambda k: split(m[k]))


def regret(m, t):
    return max(map(split, m.values())) - (split(m[t]) if t in m else 0)


@cache
def panels():
    taken = {signature(r["menu"]) for r in cases()}
    out = {}
    for stage in ("train", "cal", "check"):
        rng = Random("muse-v1/" + stage)
        out[stage] = []
        for key, j in zip(rng.sample(LABELS, 8), rng.sample(range(8), 8)):
            order = rng.sample(LABELS.replace(key, ""), 7)
            order.insert(j, key)
            while True:
                counts = rng.sample([3, 2, 1, 7, 6, 5, rng.choice([1, 7])], 7)
                counts.insert(j, 4)
                m = {
                    v: "".join(rng.sample("1" * c + "0" * (8 - c), 8))
                    for v, c in zip(order, counts)
                }
                s = signature(m)
                if (
                    min(s) > 0
                    and s not in taken
                    and len(
                        {
                            min(col, col.translate(str.maketrans("10", "01")))
                            for col in m.values()
                        }
                    )
                    == 8
                ):
                    break
            taken.add(s)
            out[stage].append(m)
    return out


def report(ms):
    def fixed(fn):
        return [sum(fn(m, i) == best(m) for m in ms) for i in range(8)]

    return dict(
        labels=fixed(lambda m, i: LABELS[i]),
        positions=fixed(lambda m, i: list(m)[i]),
        first_one=sum(
            next((k for k, v in m.items() if v[0] == "1"), next(iter(m))) == best(m)
            for m in ms
        ),
        random_loss=avg(regret(m, t) for m in ms for t in m),
        count=sum(
            min(m, key=lambda v: abs(m[v].count("1") - 4)) == best(m) for m in ms
        ),
    )


def run():
    return dict(metrics={a: report(v) for a, v in panels().items()}, records=panels())


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
