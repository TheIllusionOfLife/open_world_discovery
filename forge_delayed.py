import json
from forge_author import DEV, value, loss, avg, read, build


def select(e, fit, bad, vs, repair):
    keep = [a for a, (f, _, b) in vs.items() if f < fit and (not repair or b < bad)]
    return min(keep, key=lambda a: vs[a][0], default=e)


def plans():
    train = read("author")["train"]
    out = []
    for r, u in zip(read("room")["records"], read("witness")["records"], strict=True):
        assert r["i"] == u["i"]
        e = r["e"]
        args = (e, value(e, train), loss(e, train[r["j"]]), r["options"])
        q = u["plans"]
        out.append(
            dict(
                initial=q["old"],
                real=q["real"],
                reverse=q["reverse"],
                stall=e,
                fit=select(*args, False),
                repair=select(*args, True),
                cover="C",
                uniform="",
            )
        )
    return out


def summarize(ps, rs):
    out = {}
    for a in ps[0]:
        values = [(loss(t[a], r), loss(t["stall"], r)) for r in rs for t in ps]
        out[a] = dict(
            error=avg(x for x, y in values),
            wins=sum(x < y for x, y in values),
            losses=sum(x > y for x, y in values),
            ties=sum(x == y for x, y in values),
            by={
                k: avg(value(t[a], [r for r in rs if r["k"] == k]) for t in ps)
                for k in DEV
            },
        )
    return out


def run():
    ps = plans()
    rows = build(4)
    return dict(
        metrics=summarize(ps, rows),
        previous=summarize(ps, read("author")["test"]),
        plans=ps,
        rows=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
