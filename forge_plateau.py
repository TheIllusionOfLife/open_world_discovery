from relay import main
from random import Random
from forge_author import ask, parse, read, value, avg
from forge_shuffle import shuffle


def stalled(vs):
    return round(vs[-3] - vs[-1], 6) < 0.1


def accept(e, q, tr):
    return q if parse(q) and value(q, tr) < value(e, tr) else e


def trial(s, i, e, tr, te):
    saved = [e]
    raw = []
    for j in range(4):
        keep = saved[-1]
        prev = (
            f" Last trial {raw[-1]} got {value(raw[-1], tr):.3f}."
            if raw and parse(raw[-1])
            else ""
        )
        msg = (
            f"Best {keep} got {value(keep, tr):.3f} error."
            + prev
            + " Try a different formula with lower error."
        )
        q = ask(s, f"{i}/{j}", i, msg)
        raw.append(q)
        saved.append(accept(keep, q, tr))
    fit = [value(t, tr) for t in saved]
    rng = Random(f"stall/{i}")

    def control():
        best = e
        for t in raw:
            best = accept(best, shuffle(t, rng), tr)
        return value(best, te)

    return dict(
        i=i,
        raw=raw,
        saved=saved,
        fit=fit,
        stalled=stalled(fit),
        held=[value(t, te) for t in saved],
        last=value(raw[-1] if parse(raw[-1]) else saved[-1], te),
        control=avg(control() for _ in range(16)),
    )


def frozen():
    rs = read("plateau")["records"]
    subset = [t for t in rs if t["stalled"]]
    return subset if len(subset) >= 4 else rs


def run(s):
    x = read("author")
    rs = [
        trial(s, i, e, x["train"], x["test"]) for i, e in enumerate(x["arms"]["solo"])
    ]
    return dict(
        stalled=sum(r["stalled"] for r in rs),
        invalid=sum(not parse(e) for r in rs for e in r["raw"]),
        fit=list(map(avg, zip(*(r["fit"] for r in rs)))),
        held=list(map(avg, zip(*(r["held"] for r in rs)))),
        last=avg(r["last"] for r in rs),
        control=avg(r["control"] for r in rs),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
