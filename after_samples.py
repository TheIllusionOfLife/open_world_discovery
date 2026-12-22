import json
from statistics import mean
from random import Random
from after_first import SPLIT, case, text
from after_worlds import score
from after_questions import load
from after_guard import revise


def inputs():
    return {
        text(r["i"], r["j"], r["k"]): r for r in load("second")["records"] if r["valid"]
    }


def history(i, j, rep, n):
    rows = case(SPLIT, i, j)[0]
    return Random(f"log/{i}/{j}/{rep}").choices(
        rows, weights=[w for x, y, w in rows], k=n
    )


def change(sample, a, old):
    return tuple(revise(sample, a, z, b, True) for z, b in enumerate(old))


def trials(n, update=change):
    for r in inputs().values():
        i, j, a = r["i"], r["j"], r["first"]
        rows = case(SPLIT, i, j)[0]
        for rep in range(128):
            moves = update(history(i, j, rep, n), a, r["moves"][1:])
            yield score(rows, (a, *moves)) - r["true"]


def summarize(d):
    v = list(d)
    return dict(delta=mean(v), help=mean(x > 0 for x in v), harm=mean(x < 0 for x in v))


if __name__ == "__main__":
    print(json.dumps({n: summarize(trials(n)) for n in (4, 16, 64)}, indent=2))
