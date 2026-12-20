import json
from functools import cache
from itertools import combinations
from dissent_neighbors import loss, avg
from dissent_patch import delta

ALL = set(range(16))


def remap(i):
    return (i & 5) * 2 + (i & 10) // 2


@cache
def penalty(wrong):
    return avg(loss(i, [i ^ (remap(j) if wrong else j) for j in (1, 4)]) for i in ALL)


def family(h):
    parts = [{i for i in ALL if not (i ^ h) & (1 << b)} for b in range(4)]
    return [
        {h},
        *parts,
        *[u & v for u, v in combinations(parts, 2)],
        *[ALL - (u ^ v) for u, v in combinations(parts, 2)],
        ALL,
    ]


def vote(masks, obs):
    ok = [x for x in masks if all((j in x) == v for j, v in obs.items())]
    return {i for i in ALL if 2 * sum(i in x for x in ok) > len(ok)}


def name(i):
    return (
        "single"
        if not i
        else "axis"
        if i < 5
        else "two"
        if i < 11
        else "xor"
        if i < 17
        else "all"
    )


def metric(errors):
    return round(penalty(False) + (penalty(True) - penalty(False)) * errors / 16, 7)


def check(h):
    masks = family(h)
    rows = []
    for i, x in enumerate(masks):
        records = []
        for js in combinations(sorted(ALL - {h}), 2):
            obs = {j: j in x for j in (h, *js)}
            plans = dict(
                keep=set(), replace=ALL, local=x & set(obs), vote=vote(masks, obs)
            )
            records.append({a: delta(x, v) for a, v in plans.items()})
        rows.append(
            dict(
                h=h,
                i=i,
                kind=name(i),
                stats={
                    a: [avg(v) for v in zip(*(r[a] for r in records))]
                    for a in records[0]
                },
            )
        )
    return rows


def summary(rs):
    return {
        a: dict(
            missed=avg(r["stats"][a][0] for r in rs),
            broke=avg(r["stats"][a][1] for r in rs),
            error=metric(avg(sum(r["stats"][a]) for r in rs)),
        )
        for a in rs[0]["stats"]
    }


def run():
    rs = sum((check(h) for h in range(16)), [])
    return dict(
        right=penalty(False),
        wrong=penalty(True),
        metrics=summary(rs),
        by={
            k: summary([r for r in rs if r["kind"] == k])
            for k in sorted({r["kind"] for r in rs})
        },
        records=rs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
