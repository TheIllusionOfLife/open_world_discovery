import json
from statistics import mean, stdev
from after_questions import load


def summary(matrix):
    d = list(map(mean, matrix))
    drop = [mean(d[:i] + d[i + 1 :]) for i in range(len(d))]
    return dict(
        mean=mean(d),
        families=list(map(mean, zip(*matrix, strict=True))),
        sd=stdev(d),
        drop=[min(drop), max(drop)],
        positive=sum(x > 0 for x in d),
        negative=sum(x < 0 for x in d),
        paired=d,
    )


def run(rows):
    x = {(r["i"], r["j"], r["k"]): r for r in rows}
    if len(x) != len(rows) or len(x) != 72:
        raise ValueError("expected one row per history, family and arm")

    def contrast(i, j, k):
        r = x[i, j, k]
        return (r["true"], r["true"] - r["pre"], r["true"] - r["swap"])

    out = {}
    for name, a, b, t in [
        ("CA", "C", "A", 0),
        ("CB", "C", "B", 0),
        ("BA", "B", "A", 0),
        ("adapt", "C", "A", 1),
        ("replace", "C", None, 2),
        ("relative_swap", "C", "A", 2),
    ]:
        out[name] = summary(
            [
                [
                    contrast(i, j, a)[t] - (contrast(i, j, b)[t] if b else 0)
                    for j in range(2)
                ]
                for i in range(12)
            ]
        )
    out["eligible"] = (
        min(
            out["CA"]["families"]
            + out["CB"]["families"]
            + [out["adapt"]["mean"], out["replace"]["mean"]]
        )
        > 0
    )
    return out


if __name__ == "__main__":
    print(json.dumps(run(load("second")["records"]), indent=2))
