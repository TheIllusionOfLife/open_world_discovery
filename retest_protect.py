import json
from collections import Counter
from retest_roles import bits, fill, CASES, fits, score
from retest_invent import read
from retest_voices import encode, decode


def protect(r, h, p):
    return fill(r, h, p[h]) if p else None


def kind(r, h, p):
    if p is None:
        return "missing"
    if fits(p, r, h):
        return "ok" if r == p else "infer"
    return "copy" if r[h] == p[h] else "both"


def mix(hits, e):
    return ((1 - e) * hits + e * (16 - hits)) / 16


def clean(out):
    return [
        [protect(r, h, p) for (r, h), p in zip(CASES, vec, strict=True)] for vec in out
    ]


def inspect(role, out):
    errors = Counter()
    optimal = 0
    for i, vec in enumerate(out):
        for (r, h), p, b in zip(CASES, vec, bits(i), strict=True):
            errors[kind(fill(r, h, b), h, p)] += 1
            optimal += (
                0 if role == "self" else decode(r, h, role, encode(r, h, role, b))
            ) == b
    revised = score(clean(out))
    if revised["consistent"] != 16:
        raise ValueError("missing predictions")
    return dict(
        errors=errors,
        protected=revised,
        decoder=optimal,
        accuracy={e: mix(revised["exact"], e) for e in [0, 0.1, 0.3, 0.5, 1]},
    )


def run():
    rows = read("roles")["records"]
    return dict(
        metrics={a: inspect(a, t) for a, t in rows.items()},
        records={a: clean(t) for a, t in rows.items()},
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
