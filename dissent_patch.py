import json
from itertools import combinations
from probe_design import avg


def environs():
    return dict(
        false=[0.6, 0.1, 0.1, 0.1, 0.1],
        local=[0.1, 0.6, 0.1, 0.1, 0.1],
        line=[0.1, 0.1, 0.35, 0.35, 0.1],
        block=[0.1, 0.1, 0.1, 0.1, 0.6],
    )


def pairs():
    return list(combinations(range(16), 2))


def masks(h):
    return [
        set(),
        {h},
        {i for i in range(16) if i // 4 == h // 4},
        {i for i in range(16) if i % 4 == h % 4},
        {h, h ^ 1, h ^ 4, h ^ 5},
    ]


def delta(actual, edits):
    return len(actual - edits), len(edits - actual)


def update(h, obs, p, mode):
    pool = masks(h)
    if mode == "local":
        return {j for j, b in obs if b}
    if mode == "row":
        return pool[2]
    ok = [
        (a, z)
        for a, z in zip(p, pool, strict=True)
        if all((j in z) == b for j, b in obs)
    ]
    return {
        i
        for i in range(16)
        if sum(a for a, z in ok if i in z) > sum(a for a, z in ok if i not in z) + 1e-9
    }


def assess(h, qs, p, mode):
    es = []
    for z in masks(h):
        obs = [(j, j in z) for j in qs]
        es.append(delta(z, update(h, obs, p, mode)))
    return [round(sum(a * b for a, b in zip(p, v, strict=True)), 7) for v in zip(*es)]


def options(h):
    return [(h, h ^ 2), (h ^ 2, h ^ 8), (h, h ^ 5)]


def study(h, p):
    out = {}
    for mode in ("local", "vote", "row"):
        scores = {t: assess(h, t, p, mode) for t in pairs()}
        best = min(scores, key=lambda x: sum(scores[x]))
        anchor = min((x for x in scores if h in x), key=lambda x: sum(scores[x]))
        out[mode] = dict(
            best=best,
            minimum=scores[best],
            anchor=scores[anchor],
            cross=scores[tuple(sorted(options(h)[1]))],
            uniform=[avg(v) for v in zip(*scores.values())],
        )
    return out


def run():
    rs = {a: [study(h, p) for h in range(16)] for a, p in environs().items()}
    return dict(
        metrics={
            a: {
                m: {
                    u: avg(sum(t[m][u]) for t in rows)
                    for u in ("minimum", "anchor", "cross", "uniform")
                }
                for m in rows[0]
            }
            for a, rows in rs.items()
        },
        records=rs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
