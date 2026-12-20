import json
from forge_author import VARS, read, loss, value, avg, parse
from forge_witness import example
from forge_plateau import frozen


def edits(e):
    out = set()
    for i, c in enumerate(e):
        for alphabet in (VARS, "0123456789", "+-*"):
            if c in alphabet:
                out.update(e[:i] + v + e[i + 1 :] for v in alphabet if v != c)
    return sorted(t for t in out if parse(t))


def winner(vs, base):
    return min(vs, key=lambda t: t[0])[1] if vs else base


def trial(r, tr, te):
    e = r["saved"][-1]
    j = example(e, tr)[0]

    def vals(a):
        return value(a, tr), value(a, te), loss(a, tr[j])

    fit, test, demo = vals(e)
    options = {a: vals(a) for a in edits(e)}
    fixes = [v for v in options.values() if v[2] < demo]
    accepted = [v for v in options.values() if v[0] < fit]
    both = [v for v in fixes if v[0] < fit]
    triple = [v for v in both if v[1] < test]
    return dict(
        i=r["i"],
        e=e,
        j=j,
        counts=list(map(len, (options, fixes, accepted, both, triple))),
        held=[
            test,
            winner(accepted, test),
            winner(both, test),
            min(v[1] for v in options.values()),
        ],
        options=options,
    )


def run():
    x = read("author")
    rs = [trial(r, x["train"], x["test"]) for r in frozen()]
    return dict(
        counts=list(map(sum, zip(*(r["counts"] for r in rs)))),
        support=sum(r["counts"][-1] > 0 for r in rs),
        held=list(map(avg, zip(*(r["held"] for r in rs)))),
        records=rs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
