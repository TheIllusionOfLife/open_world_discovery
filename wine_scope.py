"""Which transferred rank rules should be used? All counts use integer half credits."""

import json
from random import Random
from typing import NamedTuple

from assay_advice import COLORS, partition

ARMS = (
    "selective",
    "blanket",
    "donor",
    "local6",
    "local12",
    "local28",
    "pooled",
    "oracle",
)


class Sample(NamedTuple):
    teach: list
    private: list
    check: list
    extra: list
    test: list


def split(rows, a, b, c, d):
    pairs = list(zip(rows[::2], rows[1::2], strict=True))
    return Sample(pairs[:a], pairs[a:b], pairs[b:c], pairs[c:d], pairs[d:])


def blocks():
    rng = Random(4701)
    data = [[r[:11] for s in partition(c) for r in s] for c in COLORS]
    common = set.intersection(*[{r[:10] for r in rows} for rows in data])
    clean = []
    for rows in data:
        keep = [r for r in rows if r[:10] not in common]
        rng.shuffle(keep)
        clean.append(keep)
    groups = [
        tuple(split(rows[i : i + 128], 16, 22, 28, 44) for rows in clean)
        for i in range(0, 1280, 128)
    ]
    return groups, tuple(split(rows[1280:1352], 8, 12, 16, 24) for rows in clean)


def comparisons(pairs):
    return [
        tuple((u > v) - (u < v) for u, v in zip(a, b, strict=True)) for a, b in pairs
    ]


def credit(row, target, rule):
    j, sign = rule
    return 1 + row[target] * sign * row[j]


def fit(pairs):
    train = comparisons(pairs)
    n = len(train[0])
    return [
        max(
            ((k, s) for k in range(n) if k != j for s in (1, -1)),
            key=lambda rule: sum(credit(x, j, rule) for x in train),
        )
        for j in range(n)
    ]


def scores(pairs, rules):
    rows = comparisons(pairs)
    return [sum(credit(x, j, rule) for x in rows) for j, rule in enumerate(rules)]


def decide(peer, local):
    return [u > v for u, v in zip(peer, local, strict=True)], sum(peer) > sum(local)


def evaluate(donor, local):
    short = local.private + local.check
    rules = dict(
        donor=fit(donor),
        local6=fit(local.private),
        local12=fit(short),
        local28=fit(short + local.extra),
        pooled=fit(donor + short),
    )
    a, b = rules["donor"], rules["local6"]
    ca, cb = scores(local.check, a), scores(local.check, b)
    keep, all_in = decide(ca, cb)
    rules["selective"] = [a[i] if yes else b[i] for i, yes in enumerate(keep)]
    rules["blanket"] = a if all_in else b
    # Only now access the examination. The hindsight selector is never deployed.
    test = {k: scores(local.test, v) for k, v in rules.items()}
    delta = [x - y for x, y in zip(test["donor"], test["local6"], strict=True)]
    credits = {k: sum(v) for k, v in test.items()}
    credits["oracle"] = credits["local6"] + sum(max(0, d) for d in delta)
    ties = [i for i in range(len(a)) if ca[i] == cb[i]]
    rows = comparisons(local.test)
    return dict(
        rules=rules,
        adopt=keep,
        blanket=all_in,
        check_margin=[x - y for x, y in zip(ca, cb)],
        test_margin=delta,
        credits=credits,
        capacity=len(local.test) * len(a) * 2,
        columns={k: len({j for j, _ in policy}) for k, policy in rules.items()},
        ties={
            k: sum(credit(row, j, r) == 1 for row in rows for j, r in enumerate(policy))
            for k, policy in rules.items()
        },
        counts=dict(
            identical=sum(x == y for x, y in zip(a, b)),
            tied_other=sum(a[i] != b[i] for i in ties),
            switches=sum(v != all_in and a[i] != b[i] for i, v in enumerate(keep)),
            accept_help=sum(t and d > 0 for t, d in zip(keep, delta)),
            accept_hurt=sum(t and d < 0 for t, d in zip(keep, delta)),
            refuse_help=sum(not t and d > 0 for t, d in zip(keep, delta)),
            refuse_hurt=sum(not t and d < 0 for t, d in zip(keep, delta)),
            equal=sum(d == 0 for d in delta),
            benefit=sum(d for t, d in zip(keep, delta) if t and d > 0),
            damage=sum(-d for t, d in zip(keep, delta) if t and d < 0),
        ),
    )


def pair(block):
    return {
        color: evaluate(block[1 - i].teach, block[i]) for i, color in enumerate(COLORS)
    }


def describe(cases):
    n = sum(r["capacity"] for r in cases)
    score = {a: sum(r["credits"][a] for r in cases) / n for a in ARMS}
    return dict(
        n=n,
        score=score,
        oracle_gap={a: score["oracle"] - score[a] for a in ARMS},
        counts={k: sum(r["counts"][k] for r in cases) for k in cases[0]["counts"]},
        per_target=[sum(r["adopt"][j] for r in cases) for j in range(11)],
        ties={a: sum(r["ties"][a] for r in cases) for a in cases[0]["ties"]},
        test_columns={
            a: sum(r["columns"][a] for r in cases) for a in cases[0]["columns"]
        },
    )


def contrasts(groups):
    rng = Random(4702)
    draws = [rng.choices(range(10), k=10) for _ in range(5000)]
    out = {}
    for a in ARMS[1:]:

        def diff(j, k):
            return sum(t["credits"][k] - t["credits"][a] for t in groups[j].values())

        ds = [diff(i, "selective") for i in range(10)]
        n = sum(t["capacity"] for g in groups for t in g.values())
        replicates = sorted(sum(ds[i] for i in ids) / n for ids in draws)
        out[a] = dict(
            delta=sum(ds) / n,
            changes=ds,
            wins=sum(d > 0 for d in ds),
            ties=ds.count(0),
            losses=sum(d < 0 for d in ds),
            possible_wins=sum(diff(i, "oracle") > 0 for i in range(10)),
            interval=[replicates[124], replicates[-125]],
        )
    return out


def run():
    cohorts, tail = blocks()
    dev = describe(list(pair(tail).values()))
    paired = list(map(pair, cohorts))
    both = describe([r for group in paired for r in group.values()])
    directions = {c: describe([group[c] for group in paired]) for c in COLORS}
    d = contrasts(paired)
    checks = {a: d[a]["delta"] >= 0.01 for a in ("donor", "local12", "blanket")}
    checks.update(
        directions=all(
            r["score"]["selective"] > r["score"]["blanket"] for r in directions.values()
        ),
        full=d["local28"]["delta"] >= 0,
        wins=d["blanket"]["wins"] >= 6,
    )
    return dict(
        development=dev,
        combined=both,
        destination=directions,
        contrasts=d,
        checks=checks,
        outcome="positive" if all(checks.values()) else "negative",
        cohorts=paired,
    )


def render():
    return json.dumps(run(), indent=2, sort_keys=True)


if __name__ == "__main__":
    print(render())
