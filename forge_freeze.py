from relay import main
from random import Random
from forge_bias import parts, data, DEV, avg, value, loss, best, EDITS
from forge_author import read
from forge_shuffle import shuffle


def archive():
    x = read("delayed")["plans"]
    roles = read("author")["arms"]
    officers = read("offset")["records"]
    for i, r in enumerate(x):
        r["shuffled"] = shuffle(r["initial"], Random(f"final/{i}"))
        r.update({a: roles[a][i] for a in ("scout", "client", "service")})
        r.update(
            {"offset_" + a: e for a, e in officers[i]["plans"].items() if a != "cover"}
        )
    return x


def panel(rs, i):
    a, b = [], []
    for k in DEV:
        v = [r for r in rs if r["k"] == k]
        Random(f"freeze/{i}/{k}").shuffle(v)
        a += v[:64]
        b += v[64:]
    return a, b


def subset(rs, n):
    return sum(([r for r in rs if r["k"] == k][:n] for k in DEV), [])


def changes(e, rs):
    return parts([loss(e, t) - loss("C", t) for t in rs])


def trial(s, i, rs, ps):
    train, test = panel(rs, i)
    rng = Random(f"offers/{i}")
    opts = ["C", *rng.sample(EDITS, 3)]
    rng.shuffle(opts)
    effects = [changes(e, subset(train, 16)) for e in opts]
    actions = {}
    raw = {}
    for a in ("silent", "audit", "wrong", "net"):
        lines = []
        for letter, e, (gain, harm) in zip("ABCD", opts, effects, strict=True):
            text = f"{letter} {e}"
            if a == "net":
                text += f" excess loss {harm - gain:.4f}"
            if a == "wrong":
                gain, harm = harm, gain
            if a in ("audit", "wrong"):
                text += f" gain {gain:.4f} harm {harm:.4f}"
            lines.append(text)
        msg = (
            "Single letter only. Save a formula to minimize prediction error. C coverage D distance S spread T fraction reached. Field audit relative to coverage alone. Minimize harm minus gain. "
            + "; ".join(lines)
            + ". A B C D only."
        )
        raw[a] = s.query("26b", f"{i}/{a}", msg, "note", 8)
        actions[a] = opts["ABCD".index(raw[a])] if raw[a] in tuple("ABCD") else "C"
    for n in (4, 16, 64):
        actions[f"budget{n}"] = best(
            subset(train, n), ["C", *sorted(set(opts) - {"C"})]
        )
    actions.update(full=best(train, ["C", *EDITS]), fixed="C")
    return dict(
        i=i,
        options=opts,
        effects=effects,
        raw=raw,
        policies=ps | actions,
        loss={a: value(e, test) for a, e in actions.items()},
    )


def run(s):
    rows = data()
    records = [trial(s, i, rows, t) for i, t in enumerate(archive())]
    return dict(
        metrics={
            a: dict(
                error=avg(t["loss"][a] for t in records),
                stay=sum(t["policies"][a] == "C" for t in records),
            )
            for a in records[0]["loss"]
        },
        invalid=sum(v not in tuple("ABCD") for r in records for v in r["raw"].values()),
        records=records,
    )


if __name__ == "__main__":
    main(run)
