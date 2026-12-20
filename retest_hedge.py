import json
from retest_value import mass, paths, risk, IDS, OPS, choose
from retest_shift import actual
from muse_menus import avg

BASE = (0.05, 0.25)
MID = (0.125, 0.475)
HIGH = (0.2, 0.7)


def spend(rows, budget):
    left = budget
    gain = 0
    for score, w, d in sorted(rows, key=lambda r: -r[0]):
        t = min(w, left)
        gain += t * d / w
        left -= t
        if not left:
            break
    return gain, budget - left


def panel(n, design, truth, budget=0.1):
    e, u = design
    t, h = truth
    start = 0
    rows = []
    for i in range(n):
        for old, new, log in paths("hedge", i):
            p = old + new
            w = mass(old, new, log, e, u)
            b = [v / (n * len(OPS)) for v in mass(old, new, log, t, h)]
            q = choose(p, w, IDS, e)
            score = (risk(p, w, None, e) - risk(p, w, q, e)) / sum(w)
            orig = actual(p, w, b, None, e, t)
            start += orig
            rows.append((score, sum(b), orig - actual(p, w, b, q, e, t)))
    g, c = spend(rows, budget)
    return dict(before=start, gain=g, spent=c, after=start - g)


def run():
    records = {}
    for t in [BASE, MID, HIGH, (0.05, 0.7), (0.2, 0.25)]:
        records[str(t)] = {
            k: panel(24, v, t)
            for k, v in dict(base=BASE, mid=MID, high=HIGH, oracle=t).items()
        }
    gaps = {
        k: [a[k]["after"] - a["oracle"]["after"] for a in records.values()]
        for k in ["base", "mid", "high"]
    }
    return dict(
        metrics={k: dict(worst=max(v), mean=avg(v)) for k, v in gaps.items()},
        gaps=gaps,
        records=records,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
