import json
from math import comb
from muse_line import menus
from muse_menus import read, avg, best
from functools import cache


@cache
def misses(n):
    return sum(comb(n, j) * min(j, n - j) for j in range(n + 1)) / 2**n


def cut(ids, col):
    return [[j for j in ids if col[j] == t] for t in "01"]


def values(m, a):
    parts = cut(range(8), m[a]) if a else [list(range(8))]
    u = sum(misses(len(p)) for p in parts)
    costs = [
        [sum(misses(len(v)) for v in cut(p, m[b])) for b in m if b != a] for p in parts
    ]
    return [12.5 * t for t in (u, min(map(sum, zip(*costs))), sum(map(min, costs)))]


def run():
    rows = []
    for i, m in enumerate(menus()):
        opts = {a: values(m, a) for a in m}
        scores = dict(
            random=list(map(avg, zip(*opts.values()))),
            count=opts[best(m)],
            oracle=list(map(min, zip(*opts.values()))),
        )
        for src in ["line", "match"]:
            for r in read(src)["records"]:
                if i == r["i"]:
                    scores[src + "_" + r["a"]] = values(m, r["line"]["choice"])
        rows.append(dict(i=i, scores=scores, all=opts))
    return dict(
        metrics={
            k: list(map(avg, zip(*(r["scores"][k] for r in rows)))) for k in scores
        },
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
