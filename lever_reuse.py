import json
from lever_branch import world, avg, means, read
from lever_tariff import loss, width, marginal, TAPS
from lever_advice import RULES, PAIRS, IDS


def value(m, t, p, e=0.05, c=0.02):
    return loss(m, t, p, e) + c * max(0, width(p) - 1)


def choices(i, k):
    a, b = PAIRS[i]
    name = a if k == "E" else b
    old = next(
        r["choices"] for r in read("revision")["records"] if r["i"] == i and r["k"] == k
    )
    tables = {"E": RULES[a], "Q": RULES[b]}
    tap = min(TAPS, key=lambda p: sum(RULES[a][j] != p[j] for j in IDS))
    out = dict(
        tap=[tap],
        mix=list(tables.values()),
        explicit=[read("compiler")["records"][name]["normal"]],
    )
    for col, arm in zip(
        ["initial", "again", "revised", "mechanical"],
        ["initial", "again", "split", "mechanical_split"],
    ):
        out[col] = [tables.get(old[arm], tap)]
    return out


def threshold(a, b):
    if a >= 0:
        return 0
    return -a / (b - a) if b >= 0 else None


def case(j, r):
    i, b = divmod(j, 2)
    m = marginal(world("reuse", 8 * j + r))
    policies = choices(i, "EQ"[b])

    def score(t):
        return {k: avg(value(m, t, p) for p in ps) for k, ps in policies.items()}

    return [score(RULES[PAIRS[i][h]]) for h in [b, 1 - b]]


def run():
    rows = [case(j, r) for j in range(12) for r in range(8)]
    a, b = map(means, zip(*rows))
    return dict(
        metrics=dict(same=a, changed=b),
        threshold=threshold(*(v["mechanical"] - v["mix"] for v in (a, b))),
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
