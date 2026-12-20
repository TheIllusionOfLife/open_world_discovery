from relay import main
from random import Random
from split_revise import seeds, read, error, choices, parse, avg
from split_menu import choose


def menu(e, rs):
    seen = set()

    def fingerprint(t):
        return tuple(tuple(choices(t, r)) for r in rs)

    a = [e]
    edits = [
        e[:i] + op + e[i + 1 :]
        for i, v in enumerate(e)
        if v in "+-*"
        for op in "+-*"
        if op != v
    ]
    Random("edit/" + e).shuffle(edits)
    seen.add(fingerprint(e))
    for t in edits:
        if parse(t) and fingerprint(t) not in seen:
            a.append(t)
            seen.add(fingerprint(t))
            if len(a) == 4:
                break
    return a


def diff(u, v):
    ds = [a - b for a, b in zip(u, v, strict=True)]
    return avg(max(x, 0) for x in ds), avg(max(-x, 0) for x in ds)


def note(g, b, a):
    if a == "blank":
        return ""
    if a == "false":
        g, b = b, g
    return f" saved {g:.2f} lost {b:.2f}"


def run(s):
    train = sum(read("author")["records"].values(), [])
    test = sum(read("revise")["test"].values(), [])
    rs = []
    for i, e in enumerate(dict.fromkeys(seeds())):
        opts = menu(e, train)
        assert len(opts) == 4
        scores = {v: [error(v, r) for r in train] for v in opts}
        val = {v: avg(error(v, r) for r in test) for v in opts}
        audits = {v: diff(scores[e], scores[v]) for v in opts}
        for j, m in enumerate([opts, opts[::-1]]):
            pick = {"initial": e, "machine": min(opts, key=lambda v: avg(scores[v]))}
            invalid = []
            for a in ("blank", "true", "false"):
                vals = [v + note(*audits[v], a) for v in m]
                t = choose(
                    s,
                    f"{i}/{j}/{a}",
                    "Choose a formula for lowest prediction error. Auditor reports points saved and lost vs original "
                    + e
                    + ". Maximize saved minus lost. ",
                    vals,
                )
                if not t:
                    invalid.append(a)
                pick[a] = m[vals.index(t)] if t else e
            rs.append(
                dict(
                    i=i, j=j, menu=m, audit=audits, test=val, pick=pick, invalid=invalid
                )
            )
    return dict(
        metrics={
            a: dict(
                loss=avg(r["test"][r["pick"][a]] for r in rs),
                stable=sum(
                    r["pick"][a] == t["pick"][a] for r, t in zip(rs[::2], rs[1::2])
                ),
                invalid=sum(a in r["invalid"] for r in rs),
            )
            for a in pick
        },
        random=avg(v for r in rs for v in r["test"].values()),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
