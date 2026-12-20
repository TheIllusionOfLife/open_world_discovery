import json
from statistics import mean
from shake_lab import evaluate, BLOCKS
from shake_plateau import saved, update
from shake_withdraw import ARMS


def gate(x, y, stalled):
    return (
        min(mean(x), mean(y)) >= 0.05
        and sum(x[i] > 0 and y[i] > 0 for i in stalled) > len(stalled) / 2
    )


def score(i, expr):
    try:
        return evaluate(i, expr, True), False
    except ValueError:
        return evaluate(i, "0", True), True


def expert(state):
    for expr in ("(c+s+f)/w", "c*log(a)", "s*log(a)"):
        state = update(state, expr)
    return state["best"]


def choices():
    baseline = saved("plateau")["traces"]
    final = saved("withdraw")["rows"]
    return {a: [r["best"] for r in final[a]] for a in ARMS} | dict(
        reference=[expert(t) for t in baseline], linear=["0"] * 8
    )


def run():
    ids = saved("plateau")["plateaus"]
    scores = {}
    for a, exprs in choices().items():
        results = [score(i, exprs[i]) for i in BLOCKS]
        vals = [v for v, _ in results]
        scores[a] = dict(
            rmse=round(mean(vals), 6),
            stalled=round(mean(vals[i] for i in ids), 6),
            fallback=sum(f for _, f in results),
            by_split=vals,
        )
    diffs = {}
    for arm, s in scores.items():
        if arm == "personal":
            continue
        d = [
            round(a - b, 6)
            for a, b in zip(s["by_split"], scores["personal"]["by_split"], strict=True)
        ]
        diffs[arm] = dict(
            gain=round(mean(d), 6), stalled=round(mean(d[i] for i in ids), 6), paired=d
        )
    x, y = (diffs[k]["paired"] for k in ("continue", "noise"))
    return dict(
        passed=gate(x, y, ids),
        stalled_wins=[i for i in ids if x[i] > 0 and y[i] > 0],
        contrasts=diffs,
        scores=scores,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
