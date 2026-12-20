from relay import main
import re
from split_rewire import panels, L
from split_outside import X, avg, f, pools, err
from itertools import product
from functools import cache


def parse(t):
    if re.fullmatch("[01]{5} +[01]{5}", t):
        return t.split()


def pool(o, c):
    return sum(pools(o), []) + [L.replace(c, "")]


def value(es):
    return (4 * es[0] + 4 * es[1] + es[2]) / 9


@cache
def mask(p, x):
    return tuple(f(h, x) for h in p)


def errors(a, qs):
    zs = list(zip(*(mask(tuple(a), x) for x in qs))) if qs else [0] * len(a)
    es = [err(tuple(v for v, k in zip(a, zs) if k == z), h) for h, z in zip(a, zs)]
    return [avg(es[:4]), avg(es[4:8]), es[8]]


def bench(a):
    e = [errors(a, q) for q in product(X, repeat=2)]
    b = errors(a, None)
    return dict(
        none=b,
        best=min(e, key=value),
        safe=min((z for z in e if all(x <= y for x, y in zip(z, b))), key=value),
        random=list(map(avg, zip(*e))),
    )


def run(s):
    rows = []
    for i, (h, o, b, c) in enumerate(panels()):
        a = pool(o, c)
        log = " ".join(f"{x}:{y}" for x, y in o.items())
        r = bench(a)
        texts = {}
        warn = " Inspector: it could also require FOUR."
        for k, msg in dict(
            solo="",
            warn=warn,
            guide=warn
            + " Technician: start with the lit setting. Turn off a different single active switch in each test.",
        ).items():
            t = s.query(
                "26b",
                f"{i}/{k}",
                f"Lamp lights iff all required switches are on. Assume two or three required. ABCDE:lamp {log}. Design two tests to predict future readings accurately.{msg} Output only two five-bit strings separated by space.",
                "note",
                24,
            )
            texts[k] = t
            r[k] = errors(a, parse(t))
        rows.append(dict(h=h, outputs=texts, errors=r))

    def stats(k):
        e = list(map(avg, zip(*(v["errors"][k] for v in rows))))
        return dict(
            groups=e,
            overall=round(value(e), 6),
            invalid=sum(parse(v["outputs"][k]) is None for v in rows)
            if k in texts
            else 0,
        )

    return dict(metrics={k: stats(k) for k in r}, records=rows)


if __name__ == "__main__":
    main(run)
