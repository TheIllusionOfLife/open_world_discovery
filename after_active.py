import json
from after_samples import history, inputs, case, SPLIT, summarize, change, score
from after_drift import drift


def flip(x, a):
    return tuple(t ^ int(i == a) for i, t in enumerate(x))


def predict(data, x):
    v = sum(2 * y - 1 for t, y, _ in data if t == x)
    return int(v > 0) if v else None


def pick(old, a, pool, budget):
    def priority(i):
        x = pool[i]
        return {predict(old, x), predict(old, flip(x, a))} == {0, 1}

    return sorted(range(len(pool)), key=priority, reverse=True)[:budget]


def decide(old, a, moves, labels):
    def value(invert):
        v = 0
        for x, y, _ in labels:
            p = predict(old, flip(x, a) if invert else x)
            if p is not None:
                v += 1 if p == y else -1
        return v

    gap = value(True) - value(False)
    if not gap:
        return moves
    return change(drift(old, a, 12 if gap > 0 else 0), a, moves)


def batches(count, start):
    for r in inputs().values():
        i, j = r["i"], r["j"]
        rows, t, _ = case(SPLIT, i, j)
        for rep in range(start, start + 128):
            data = history(i, j, rep, 28)
            yield rows, r, drift(data[:12], t[0], count), data[12:]


def run(count):
    d = {k: [] for k in ("random", "active", "fresh")}
    for rows, r, old, pool in batches(count, 640):
        a, m = r["first"], r["moves"][1:]
        ids = pick(old, a, [x for x, y, w in pool], 2)
        for k, v in dict(
            random=decide(old, a, m, pool[:2]),
            active=decide(old, a, m, [pool[i] for i in ids]),
            fresh=change(pool[:2], a, m),
        ).items():
            d[k].append(score(rows, (a, *v)) - r["true"])
    return {k: summarize(v) for k, v in d.items()}


if __name__ == "__main__":
    print(json.dumps({n: run(n) for n in (0, 12)}, indent=2))
