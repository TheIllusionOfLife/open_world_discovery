from relay import main
import json
from functools import cache
from dissent_field import DEV, ROOT, draw, errors, pick, avg


def read(name):
    a = json.loads((ROOT / f"dissent_{name}.json").read_text())
    return a.get("result", a)


@cache
def past(k):
    return read("field")["records"][k]


def prior(rs, p):
    return [
        avg(r["loss"]["3"][a] for r in rs if r["part"] != p)
        for a in ("spread", "cover")
    ]


def case(k, p, start=100):
    for i in range(start, start + 100):
        t = draw(k, p, i)
        ids = [pick(t["options"], j) for j in (2, 1)]
        if ids[0] != ids[1]:
            return t | dict(ids=ids, past=prior(past(k), p))
    raise ValueError(k)


def choose(ans, order):
    return order[1] if ans == "B" else order[0]


def ask(s, key, text, order):
    opts = " ".join(
        f"{label} {option}" for label, option in zip("AB", order, strict=True)
    )
    return s.query("26b", key, f"{text} {opts}. Reply A or B only.", "note", 8)


def summary(rows, col="loss"):
    return {
        k: {
            a: avg(r[col][a] for r in rows if k == "all" or r["k"] == k)
            for a in rows[0][col]
        }
        for k in ("all", *DEV)
    }


def episode(s, k, p):
    x = case(k, p)
    v = x["past"]
    names = ["maximize spread", "maximize coverage"]
    order = [0, 1] if p % 2 else [1, 0]
    tech = "As an inspector I recommend spread."

    def note(z):
        return tech + f" Earlier errors: spread {z[0]:.2f}, coverage {z[1]:.2f}."

    notes = dict(
        solo="",
        tech=tech,
        user="As a customer I recommend coverage.",
        true=note(v),
        false=note(v[::-1]),
    )
    raw = {
        a: ask(
            s,
            f"{k}/{p}/{a}",
            "Choose a sampling rule to minimize future absolute prediction error. " + n,
            [names[j] for j in order],
        )
        for a, n in notes.items()
    }
    vs = errors(x)["3"]
    pair = [vs[j] for j in x["ids"]]
    picks = {a: choose(t, order) for a, t in raw.items()}
    picks.update(prior=v.index(min(v)), spread=0, cover=1)
    return x | dict(
        raw=raw,
        picks=picks,
        loss={a: pair[j] for a, j in picks.items()}
        | dict(best=min(pair), random=avg(pair)),
    )


def run(s):
    rs = [episode(s, k, p) for k in DEV for p in range(1, 5)]
    return dict(metrics=summary(rs), choices=summary(rs, "picks"), records=rs)


if __name__ == "__main__":
    main(run)
