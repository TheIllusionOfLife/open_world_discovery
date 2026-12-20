import json
from itertools import product
from muse_carry import bundle, ARMS, avg, read, POLICIES


def possible(rs, v, a):
    pools = [[v[r["plans"][a]]] if r["valid"][a] else list(v.values()) for r in rs]
    return [avg(z) for z in product(*pools)]


def interval(x, y):
    return [round(min(x) - max(y), 6), round(max(x) - min(y), 6)]


def run():
    ps = bundle()
    v = {p: t[0] for p, t in read("carry")["values"].items()}
    scores = {a: possible(ps, v, a) for a in ARMS}

    def fixed(k):
        return {
            a: avg(v[r["plans"][a] if r["valid"][a] else k] for r in ps) for a in ARMS
        }

    fill = {p: fixed(p) for p in POLICIES}
    ds = [round(t["fixed"] - t["personal"], 6) for t in fill.values()]
    train = read("draft")["metrics"]
    complete = [r for r in ps if all(r["valid"].values())]
    return dict(
        metrics=dict(
            gap=interval(scores["fixed"], scores["personal"]),
            common=[min(ds), max(ds)],
            best={a: min(vs) for a, vs in scores.items()},
            direct=v["BV"],
            random=avg(v.values()),
            fit=v[min(train, key=train.get)],
            complete=len(complete),
            complete_loss={a: avg(v[r["plans"][a]] for r in complete) for a in ARMS},
        ),
        shared=fill,
        values=scores,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
