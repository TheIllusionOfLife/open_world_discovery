from itertools import combinations, product
from random import Random
from lens_world import rows, errors
from lens_pairs import voices
from lens_miss import OPERATOR
from relay import main

INSPECTOR = "I inspect quality. This is a two by two table. Does the change from row one to two match the change from three to four?"


def tables(x):
    ids = {r: j for j, r in enumerate(x)}
    out = []
    for a, b in combinations(range(4), 2):
        table = []
        for u, v in product((1.0, 2.0), repeat=2):
            r = [1.5] * 4
            r[a], r[b] = u, v
            table.append(ids[tuple(r)])
        out.append(table)
    return out


def select(x, e):
    def effect(ids):
        a, b, c, d = ids
        return abs((e[b] - e[a]) - (e[d] - e[c]))

    return max(tables(x), key=effect)


def choose(t):
    i = t["i"]
    return select(rows(i, 1), errors(i, t["best"]))


def random_table(t):
    return Random(f"table-{t['i']}").choice(tables(rows(t["i"], 1)))


def run(s):
    r = voices(s, choose, {"operator": OPERATOR, "inspector": INSPECTOR})
    u = voices(s, random_table, {"random": INSPECTOR})
    return {k: r[k] | u[k] for k in r}


if __name__ == "__main__":
    main(run)
