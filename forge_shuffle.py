import json
from random import Random
from forge_author import read, VARS, choices, avg, value


def restore(e):
    return e.removesuffix("+ 0.5").strip()


def shuffle(e, rng):
    return e.translate(str.maketrans(VARS, "".join(rng.sample(VARS, 4))))


def screen(es, train, test):
    fits = [value(e, train) for e in es]
    counts = len({tuple(tuple(choices(e, r)) for r in train) for e in es})
    winner = es[fits.index(min(fits))]
    return dict(
        selected=winner,
        error=value(winner, test),
        fit=min(fits),
        unique=counts,
        literal=len(set(es)),
    )


def run():
    x = read("author")
    tr, te = x["train"], x["test"]
    base = value("C", te)
    rows = {}
    for a, es in x["arms"].items():
        rng = Random("shuffle/" + a)
        control = [screen([shuffle(e, rng) for e in es], tr, te) for _ in range(32)]
        m = screen(es, tr, te)
        rows[a] = dict(
            **m,
            corrected=screen(list(map(restore, es)), tr, te),
            permuted=avg(t["error"] for t in control),
            variety=avg(t["unique"] for t in control),
            beats_cover=sum(t["error"] < base for t in control),
            beats_original=sum(t["error"] < m["error"] for t in control),
            controls=control,
        )
    return dict(
        metrics={
            k: {
                a: t[a]
                for a in (
                    "selected",
                    "unique",
                    "literal",
                    "error",
                    "permuted",
                    "variety",
                    "beats_cover",
                )
            }
            for k, t in rows.items()
        },
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
