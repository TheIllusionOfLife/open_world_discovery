import json
from itertools import permutations
from split_pair import L, decode, grade, compat, cases, read, ROLES, f


def orbit(h, o):
    rest = "".join(c for c in L if c not in h)
    for p in permutations(rest):
        a = L.translate(str.maketrans(rest, "".join(p)))
        yield {"".join(x[L.index(c)] for c in a): v for x, v in o.items()}


def repairs(h, o, t):
    a, x = decode(t)
    pool = set(compat(o)) - {h}
    return [
        grade(h, o, t) == "pass",
        a in pool,
        any(f(v, x) != f(h, x) for v in pool),
        bool(pool),
    ]


def run():
    rec = []
    for r, (h, o) in zip(read("pair")["records"], cases(), strict=True):
        for a, t in r["replies"].items():
            z = [repairs(h, v, t) for v in orbit(h, o)]
            rec.append(
                dict(h=h, a=a, observed=z[0], others=list(map(sum, zip(*z[1:]))))
            )

    def totals(a):
        return {
            key: list(
                map(sum, zip(*(r[key] for r in rec if a == "all" or r["a"] == a)))
            )
            for key in ("observed", "others")
        }

    return dict(metrics={a: totals(a) for a in ["all", *ROLES]}, records=rec)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
