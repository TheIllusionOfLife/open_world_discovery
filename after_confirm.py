import json
from after_samples import change, inputs, history, summarize, case, SPLIT, score


def confirm(s, a, old):
    m = len(s) // 2
    u, v = change(s[:m], a, old), change(s[m:], a, old)
    return tuple(x if x == y else b for x, y, b in zip(u, v, old, strict=True))


def accept(base, new):
    return new["harm"] <= base["harm"] / 2 and new["delta"] >= base["delta"] * 0.75


def evaluate(fn, start, n=16):
    d = []
    for r in inputs().values():
        i, j, a = r["i"], r["j"], r["first"]
        rows = case(SPLIT, i, j)[0]
        for rep in range(start, start + 128):
            m = fn(history(i, j, rep, n), a, r["moves"][1:])
            d.append(score(rows, (a, *m)) - r["true"])
    return summarize(d)


def run(start):
    b, c = evaluate(change, start), evaluate(confirm, start)
    return dict(base=b, split=c, accepted=accept(b, c))


if __name__ == "__main__":
    print(json.dumps([run(0), run(128)], indent=2))
