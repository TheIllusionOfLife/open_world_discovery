"""Which reading to request if two disagree? Reconstruct from recorded indoor changes."""

from itertools import combinations
import json
from random import Random
import room_order as r

DAY = (1 << 138) - 1
N = 4 * 138
ARMS = ("peer", "overall", "offset", "local", "local_overall", "type", "uniform")
COMPARISONS = (*ARMS[1:], "oracle", "worst")
SLICES = ("5", "9", "T", "RH")
UNIT = 12  # LCM of all possible tie sizes.
TOTAL = 16 * 180 * N * UNIT


def windows():
    dates = list(r.load())
    if len(dates) != 136:
        raise ValueError("expected exactly 136 complete days")
    return [(dates[i : i + 4], dates[i + 4 : i + 8]) for i in range(8, len(dates), 8)]


def settings():
    return [
        (ab, s, t)
        for ab in combinations(r.SENSORS, 2)
        for s in r.TRAIN
        for t in r.HELD
        if s[0] == t[0]
    ]


def candidates(ab):
    return [s for s in r.SENSORS if s not in ab]


def shift(bits):
    """Exchange the two halves of one 138-slot day."""
    return (bits >> 69) | ((bits << 69) & DAY)


def select(hits):
    top = max(hits)
    return sum(1 << j for j, x in enumerate(hits) if x == top)


def credit(mask, hits):
    return sum(x for i, x in enumerate(hits) if mask >> i & 1) * (
        UNIT // mask.bit_count()
    )


def bound(x, y, n):
    """Largest possible change in expected twelfths under shared test outcomes."""
    m = max(x.bit_count(), y.bit_count())
    return n * (m - (x & y).bit_count()) * (UNIT // m)


def tally(days, ab, goal, mode):
    a, b = ab
    counts = [0] * 4
    options = candidates(ab)
    for d in days:
        active = d[a] ^ d[b]
        if mode == "offset":
            active = shift(active)
        elif mode == "overall":
            active = DAY
        for j, s in enumerate(options):
            counts[j] += (active & ~(d[goal] ^ d[s])).bit_count()
    return counts


def training(days, ab, source, target):
    return dict(
        peer=tally(days, ab, source, "dispute"),
        overall=tally(days, ab, source, "overall"),
        offset=tally(days, ab, source, "offset"),
        local=tally(days, ab, target, "dispute"),
        local_overall=tally(days, ab, target, "overall"),
    )


def rules(ab, target, trained):
    return {key: select(v) for key, v in trained.items()} | {
        "type": select([int(c[0] == target[0]) for c in candidates(ab)]),
        "uniform": 15,
    }


def choose(days, ab, source, target):
    return rules(ab, target, training(days, ab, source, target))


def held(days, ab, goal):
    a, b = ab
    n = right = 0
    for d in days:
        dispute = d[a] ^ d[b]
        n += dispute.bit_count()
        right += (DAY & ~dispute & ~(d[a] ^ d[goal])).bit_count()
    return n, right, tally(days, ab, goal, "dispute")


def block(train, test):
    rows = []
    for ab, source, target in settings():
        recorded = training(train, ab, source, target)
        masks = rules(ab, target, recorded)
        n, agree, hits = held(test, ab, target)
        resolved = {a: credit(mask, hits) for a, mask in masks.items()}
        resolved.update(oracle=UNIT * max(hits), worst=UNIT * min(hits))
        scores = {a: x + UNIT * agree for a, x in resolved.items()}
        rows.append(
            dict(
                ab=ab,
                source=source,
                target=target,
                train_hits=recorded,
                train_n=sum((d[ab[0]] ^ d[ab[1]]).bit_count() for d in train),
                masks=masks,
                disputes=n,
                agreed_hits=agree,
                hits=hits,
                score=scores,
            )
        )
    return rows


def verdict(delta, wins, directions):
    primary = (
        min(delta["overall"], delta["offset"]) * 200 >= TOTAL
        and wins >= 10
        and min(directions) > 0
    )
    return primary, primary and min(
        delta[k] for k in ("local", "local_overall", "type")
    ) >= 0


def partition(rows, key):
    return [z for z in rows if key in z["target"]]


def gap(row, comp):
    return row["score"]["peer"] - row["score"][comp]


def potential(row, comp):
    m = row["masks"]
    return bound(m["peer"], m[comp], row["disputes"])


def contrast(blocks, comp, draws):
    rows = [z for b in blocks for z in b]
    diffs = [gap(z, comp) for z in rows]
    per = [sum(gap(z, comp) for z in b) for b in blocks]
    boot = sorted(sum(per[i] for i in ids) for ids in draws)
    out = dict(
        net=sum(diffs),
        fraction=sum(diffs) / TOTAL,
        per_block=per,
        interval=[boot[124] / TOTAL, boot[4875] / TOTAL],
        wins=sum(x > 0 for x in per),
        ties=per.count(0),
        losses=sum(x < 0 for x in per),
        by_target={
            k: sum(gap(z, comp) for z in partition(rows, k)) / (TOTAL // 2)
            for k in SLICES
        },
    )
    if comp in ("overall", "offset"):
        m = [z["masks"] for z in rows]
        out.update(
            identical=sum(x["peer"] == x[comp] for x in m),
            disjoint=sum(x["peer"] & x[comp] == 0 for x in m),
            potential=sum(potential(z, comp) for z in rows) / TOTAL,
            potential_by_target={
                k: sum(potential(z, comp) for z in partition(rows, k)) / (TOTAL // 2)
                for k in SLICES
            },
            possible_blocks=sum(any(potential(z, comp) > 0 for z in b) for b in blocks),
            improved=sum(x > 0 for x in diffs),
            equal=diffs.count(0),
            worse=sum(x < 0 for x in diffs),
            improved_only=sum(max(0, x) for x in diffs) / TOTAL,
        )
    return out


def analyze(blocks):
    rng = Random(4562)
    draws = [rng.choices(range(16), k=16) for _ in range(5000)]
    rows = [row for items in blocks for row in items]
    if len(blocks) != 16 or any(len(b) != 180 for b in blocks):
        raise ValueError("incomplete blocks")
    comp = {a: contrast(blocks, a, draws) for a in COMPARISONS}
    ref = comp["overall"]
    primary, adopt = verdict(
        {a: z["net"] for a, z in comp.items()}, ref["wins"], ref["by_target"].values()
    )
    disputes = sum(z["disputes"] for z in rows)
    correct = UNIT * sum(z["agreed_hits"] for z in rows)
    scores = {}
    for a in ("peer", *COMPARISONS):
        n = sum(z["score"][a] for z in rows)
        scores[a] = dict(
            twelfths=n,
            accuracy=n / TOTAL,
            resolution=(n - correct) / (UNIT * disputes) if disputes else None,
            tied_settings=sum(z["masks"][a].bit_count() > 1 for z in rows)
            if a in ARMS
            else None,
            oracle_gap=sum(z["score"]["oracle"] - z["score"][a] for z in rows) / TOTAL,
        )
    return dict(
        scores=scores,
        comparisons=comp,
        outcome="positive" if primary else "negative",
        adopt=adopt,
        windows=len(rows) * N,
        disputes=disputes,
        agreed_correct=correct // UNIT,
        test_reads=2 * len(rows) * N + disputes,
        settings=len(rows),
        unique_train_bits=16 * N * len(r.ALL),
        unique_test_bits_with_answers=16 * N * (len(r.SENSORS) + len(r.HELD)),
    )


def compact(row):
    # Per setting: training selectors and their votes, then held sufficient statistics.
    return [
        *row["ab"],
        row["source"],
        row["target"],
        row["train_n"],
        *[row["train_hits"][a] for a in ARMS[:5]],
        [row["masks"][a] for a in ARMS],
        row["disputes"],
        row["agreed_hits"],
        row["hits"],
    ]


def render():
    data = r.load()
    splits = windows()
    blocks = [
        block([data[t] for t in train], [data[t] for t in test])
        for train, test in splits
    ]
    lines = [json.dumps(analyze(blocks), indent=2, sort_keys=True)[:-2] + ","]
    info = dict(
        columns=[
            "first",
            "second",
            "source",
            "recipient",
            "train_disputes",
            *ARMS[:5],
            "winner_masks",
            "disputes",
            "agreed_correct",
            "third_correct",
        ],
        arm_order=ARMS,
        measurements=r.SENSORS,
        block_dates=splits,
    )
    lines.append('  "layout": ' + json.dumps(info, sort_keys=True) + ",")
    lines.append('  "blocks": [')
    for i, b in enumerate(blocks):
        lines.append("    [")
        lines.append(
            ",\n".join(
                "      " + json.dumps(compact(row), separators=(",", ":")) for row in b
            )
        )
        lines.append("    ]" + ("," if i < len(blocks) - 1 else ""))
    return "\n".join(lines + ["  ]", "}"])


if __name__ == "__main__":
    print(render())
