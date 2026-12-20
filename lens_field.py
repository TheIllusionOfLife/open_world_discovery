from functools import cache
from itertools import combinations
from lens_world import FIELD, rows, errors
from lens_start import start
from lens_miss import note, report, OPERATOR
from lens_sample import pick
from lens_transfer import compare, lesson, ARMS
from relay import main

TESTER = "I'm a product tester. I found similar cases. Compare the first pair and the second pair separately. Other settings may differ slightly."


def match(x, y):
    diffs = sorted(round(abs(u - v), 10) for u, v in zip(x, y, strict=True))
    return diffs[-1] >= 0.2 and diffs[-2] <= 0.1


@cache
def choose(i):
    x = rows(i, 1)
    e = errors(i, "0")
    pairs = [(a, b) for a, b in combinations(range(len(x)), 2) if match(x[a], x[b])]
    ids = []
    for a, b in sorted(pairs, key=lambda p: -abs(e[p[0]] - e[p[1]])):
        if a not in ids and b not in ids:
            ids.extend([a, b])
        if len(ids) == 4:
            return ids
    return []


def message(a, i):
    t = start(i)
    if a == "miss":
        return note(t)
    if a == "random":
        return report(t, pick(i))
    if a in ("operator", "tester"):
        ids = choose(i)
        return report(t, ids, TESTER if a == "tester" else OPERATOR) if ids else ""
    return lesson(a, i - 12)


def run(s):
    r = compare(
        s, ("blank", *ARMS, "miss", "random", "operator", "tester"), FIELD, message
    )
    return r | dict(matches=[choose(i) for i in FIELD])


if __name__ == "__main__":
    main(run)
