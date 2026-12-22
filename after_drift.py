import json
from after_samples import inputs, history, summarize, case, SPLIT, score, change
from after_robust import stable


def drift(rows, root, count):
    return [
        (tuple(v ^ int(k == root and n < count) for k, v in enumerate(x)), y, w)
        for n, (x, y, w) in enumerate(rows)
    ]


def panels(count, start=384):
    for r in inputs().values():
        i, j = r["i"], r["j"]
        rows, t, _ = case(SPLIT, i, j)
        for rep in range(start, start + 128):
            data = history(i, j, rep, 16)
            yield r, rows, drift(data, t[0], count), rep


def delta(r, rows, s, fn=change):
    a = r["first"]
    return score(rows, (a, *fn(s, a, r["moves"][1:]))) - r["true"]


def run(count):
    data = list(panels(count))
    return {
        k: summarize(delta(r, rows, s[offset:], fn) for r, rows, s, _ in data)
        for k, offset, fn in [
            ("all", 0, change),
            ("stable", 0, stable),
            ("recent", count, change),
        ]
    }


if __name__ == "__main__":
    print(json.dumps({n: run(n) for n in range(0, 17, 4)}, indent=2))
