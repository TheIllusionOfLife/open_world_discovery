import json
from statistics import mean
from after_first import SPLIT, case
from after_worlds import bench
from after_questions import load


def baselines():
    return {(i, j): bench(case(SPLIT, i, j)[0]) for i in range(12) for j in range(2)}


def fill(r, b):
    return {k: r["true"] if r["valid"] else b[k] for k in ("random", "fixed")}


def run():
    base = baselines()
    out = {}
    for k in "ABC":
        rows = [r for r in load("second")["records"] if r["k"] == k]
        scores = [fill(r, base[r["i"], r["j"]]) for r in rows]
        out[k] = {
            m: [mean(s[m] for s, r in zip(scores, rows) if r["j"] == j) for j in (0, 1)]
            for m in scores[0]
        }
    out["always"] = {
        m: [mean(b[m] for (_, h), b in base.items() if h == j) for j in (0, 1)]
        for m in base[0, 0]
    }
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
