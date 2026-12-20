from muse_session import main
from muse_line import compare, METHODS
from muse_menus import read


def pair(xs, ys, key, a):
    def index(rs):
        ps = [(r["i"], r[key]["hit"]) for r in rs if r["a"] == a]
        if len(dict(ps)) != len(ps) or not ps:
            raise ValueError("bad menu keys")
        return dict(ps)

    x, y = index(xs), index(ys)
    if set(x) != set(y):
        raise ValueError("different menus")
    z = [(x[k], y[k]) for k in x]
    return [
        z.count(t) for t in [(True, False), (False, True), (True, True), (False, False)]
    ]


def run(s):
    t = compare(s, "muse")
    u = read("line")
    return t | dict(
        paired={
            b: {a: pair(t["records"], u["records"], b, a) for a in METHODS}
            for b in t["metrics"]
        }
    )


if __name__ == "__main__":
    main(run)
