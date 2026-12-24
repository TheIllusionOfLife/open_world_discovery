from itertools import product
from random import Random
from after_worlds import score
from after_calibrate import query, valid
from muse_session import main

KEYS = "PQRS"


def table(i):
    r = Random(f"practice298/{i}")
    return [
        (x, r.randrange(2), 1) for x in r.sample(list(product(range(2), repeat=4)), 10)
    ]


def prompt(i):
    return (
        "Each row is an equally likely machine. Read two distinct tests to predict its target by majority of matching rows. Maximize expected accuracy. Reply with just three letters from PQRS: first test, next if first is 0, next if first is 1. The last two may coincide.\nPQRS target\n"
        + "\n".join("".join(map(str, x)) + f" {y}" for x, y, _ in table(i))
    )


def decode(s):
    s = s.strip()
    if len(s) == 3 and set(s) <= set(KEYS) and s[0] not in s[1:]:
        return tuple(map(KEYS.index, s))


def diagnose(i, s):
    rows = table(i)
    t = decode(s)
    plans = {
        p: score(rows, p) for p in product(range(4), repeat=3) if p[0] not in p[1:]
    }
    best = max(plans.values())
    actual = score(rows, t or (None,) * 3)
    root = max(v for p, v in plans.items() if p[0] == t[0]) if t else actual
    return dict(plan=s.strip() if t else None, actual=actual, root=root, best=best)


def run(s):
    out = []
    for i in range(12):
        r = query(s, "muse", f"practice/{i}", prompt(i))
        out.append(diagnose(i, r["raw"] if valid(r) else ""))
    return out


if __name__ == "__main__":
    main(run, study="after_practice")
