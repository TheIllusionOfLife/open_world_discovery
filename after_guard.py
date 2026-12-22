import json
from statistics import mean
from after_first import SPLIT, case
from after_worlds import bench, score
from after_questions import load


def revise(rows, a, z, b, uniform):
    pool = [(x, y, 1 if uniform else w) for x, y, w in rows if x[a] == z]
    other = 3 - a - b

    def hits(k):
        return sum(
            max(
                sum(w for x, y, w in pool if x[k] == v and y == label)
                for label in (0, 1)
            )
            for v in (0, 1)
        )

    return other if hits(other) > hits(b) else b


def audit(r, uniform):
    rows = case(SPLIT, r["i"], r["j"])[0]
    if not r["valid"]:
        return bench(rows)["fixed"], 0, 0
    a = r["first"]
    old = r["moves"][1:]
    new = [revise(rows, a, z, b, uniform) for z, b in enumerate(old)]
    v = score(rows, (a, *new))
    return v, sum(x != y for x, y in zip(old, new)), v - r["true"]


def run(uniform):
    for k in "ABC":
        scores, changes, diff = zip(
            *(audit(r, uniform) for r in load("second")["records"] if r["k"] == k)
        )
        yield dict(
            accuracy=mean(scores),
            edits=sum(changes),
            help=sum(d > 0 for d in diff),
            harm=sum(d < 0 for d in diff),
        )


if __name__ == "__main__":
    print(
        json.dumps(
            {k: list(run(k == "uniform")) for k in ("weighted", "uniform")}, indent=2
        )
    )
