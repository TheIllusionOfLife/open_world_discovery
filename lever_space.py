import json
from lever_branch import (
    STATES,
    cost,
    world,
    avg,
    means,
    DOMAINS,
    EDGE as EDGE,
    VOTE as VOTE,
)

TABLES = [f"{i:08b}" for i in range(256)]
TAPS = ["".join(f"{j:03b}"[i] for j in range(8)) for i in range(3)]


def marginal(w):
    mass = [0] * 8
    for s, v in zip(STATES, w, strict=True):
        mass[s[1 + s[0]]] += v
    return mass


def error(m, t, p):
    return sum(v for v, a, b in zip(m, t, p, strict=True) if a != b) / sum(m)


def direct(w, t, p):
    return error(marginal(w), t, p)


def evaluate(w, t):
    m = marginal(w)
    raw = {p: error(m, t, p) for p in TABLES}
    opt = {p: cost(w, t, "GLR", p) for p in TABLES}
    return dict(
        tap=min(raw[p] for p in TAPS),
        best=min(raw.values()),
        random=avg(raw.values()),
        perfect=sum(v == 0 for v in raw.values()),
        good=sum(v <= 0.1 for v in raw.values()),
        decoded_perfect=sum(v == 0 for v in opt.values()),
        decoded_random=avg(opt.values()),
        decoded_tap=min(opt[p] for p in TAPS),
    )


def run():
    rows = {
        k: [evaluate(world("space", i), t) for i in range(48)]
        for k, t in DOMAINS.items()
    }
    return dict(metrics={k: means(v) for k, v in rows.items()}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
