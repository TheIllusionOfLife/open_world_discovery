"""Bit-budgeted handoffs on archived photovoltaic rankings."""

from collections import Counter, defaultdict
import csv
import json
from random import Random

import solar_transfer as source

ARMS = ("recursive", "vote", "reset", "last", "pooled", "ghi")
SITES = "ab"
INDEX = range(4)


def read():
    data = {s: defaultdict(dict) for s in SITES}
    for site in SITES:
        source.rows(site)  # Verify previously archived per-site bytes.
    with source.FILE.open() as f:
        for site, stamp, *row in list(csv.reader(f))[1:]:
            day, hour = stamp.split()
            if hour in ("09:00:00", "12:00:00"):
                if hour in data[site][day]:
                    raise ValueError("repeated observation")
                data[site][day][hour] = list(map(float, row))
    days = sorted(
        d
        for d in set(data["a"]) & set(data["b"])
        if all(len(data[s][d]) == 2 for s in SITES)
    )
    if len(days) != 387:
        raise ValueError("unexpected day coverage")
    return days, data


def hits(early, late):
    # Rule 3 favors lower humidity. All ties select 09 UTC.
    return [
        int(
            ((early[j] <= late[j]) if j == 3 else (early[j] >= late[j]))
            == (early[4] >= late[4])
        )
        for j in INDEX
    ]


def pack(values):
    if len(values) > 4 or any(x not in INDEX for x in values):
        raise ValueError("not a byte of two-bit fields")
    return sum(v << (2 * i) for i, v in enumerate(values))


def unpack(code, n):
    return [(code >> (2 * i)) & 3 for i in range(n)]


def step(stage, current, priority, memory, prior_full):
    old = unpack(memory["recursive"], 4)
    previous = unpack(memory["last"], 4)
    private = max(priority, key=current.__getitem__)
    winners = unpack(memory["vote"], stage) + [private]
    scores = dict(
        recursive=[current[j] - old[j] for j in INDEX],
        vote=[winners.count(j) for j in INDEX],
        reset=current,
        last=[current[j] + previous[j] for j in INDEX],
        pooled=[current[j] + prior_full[j] for j in INDEX],
    )
    choices = {a: max(priority, key=v.__getitem__) for a, v in scores.items()}
    scores_gap = scores["recursive"]
    gap = [max(scores_gap) - v for v in scores_gap]
    stored = {}
    if stage < 4:
        stored = dict(
            recursive=pack([min(3, v) for v in gap]),
            vote=pack(winners),
            last=pack(current),
        )
    return dict(
        choice=choices | {"ghi": 0},
        priority=priority,
        hits=current,
        tied=[a for a, v in scores.items() if v.count(max(v)) > 1],
        clipped=sum(v > 3 for v in gap),
        memory=stored,
    ), scores["pooled"]


def chain(vectors, priorities):
    memory = dict(recursive=0, last=0, vote=0)
    full = [0] * 4
    history = []
    for stage, (row, order) in enumerate(zip(vectors, priorities, strict=True)):
        result, full = step(stage, row, order, memory, full)
        history.append(result)
        memory = result["memory"]
    return history


def prepare(records, days, rng):
    rows = []
    ties = Counter()
    for day in days:
        a, b = [records[day][t] for t in ("09:00:00", "12:00:00")]
        ties.update(source.FIELDS[1 + j] for j in range(5) if a[j] == b[j])
        rows.append(hits(a, b))
    vectors = [
        list(map(sum, zip(*rows[i : i + 3]))) for i in range(0, min(len(rows), 15), 3)
    ]
    history = chain(vectors, [rng.sample(INDEX, 4) for _ in vectors])
    return dict(
        history=history,
        held=rows[15:],
        tied_fields=ties,
        disagreements=sum(len(set(row)) > 1 for row in rows[:15]),
        distinct_private=len({h["choice"]["reset"] for h in history}),
    )


def score(panel, arm, g):
    return [row[panel["history"][g]["choice"][arm]] for row in panel["held"]]


def summarize(panels):
    out = {}
    for a in ARMS:
        paths = [[h["choice"][a] for h in p["history"]] for p in panels]
        results = [[score(p, a, g) for g in range(5)] for p in panels]
        out[a] = dict(
            hits=[sum(sum(z[g]) for z in results) for g in range(5)],
            repeated_errors=sum(
                not u and not v
                for z in results
                for left, right in zip(z, z[1:])
                for u, v in zip(left, right)
            ),
            switches=sum(x != y for path in paths for x, y in zip(path, path[1:])),
            distinct=sum(len(set(path[:4])) for path in paths),
            tied=[sum(a in p["history"][g]["tied"] for p in panels) for g in range(5)],
            final_rules=[sum(path[-1] == j for path in paths) for j in INDEX],
            pooled_matches=sum(
                path[-1] == p["history"][-1]["choice"]["pooled"]
                for path, p in zip(paths, panels)
            ),
        )
    return dict(
        arms=out,
        capacity=len(panels) * 6,
        clipped=sum(h["clipped"] for p in panels for h in p["history"][:4]),
        power_ties=sum(p["tied_fields"]["active_power_kw"] for p in panels),
        oracle=sum(max(map(sum, zip(*p["held"]))) for p in panels),
        no_test_contrast=sum(
            all(len(set(row)) == 1 for row in p["held"]) for p in panels
        ),
    )


def comparisons(blocks):
    rng = Random(4803)
    draws = [rng.choices(range(18), k=18) for _ in range(5000)]
    out = {}
    for a in ARMS:
        ds = []
        bounds = []
        for block in blocks:
            rival = sum(sum(score(block[s], a, 4)) for s in SITES)
            ds.append(sum(sum(score(block[s], "recursive", 4)) for s in SITES) - rival)
            bounds.append(
                sum(max(map(sum, zip(*block[s]["held"]))) for s in SITES) - rival
            )
        samples = sorted(sum(ds[i] for i in draw) / 216 for draw in draws)
        out[a] = dict(
            changes=ds,
            gain=sum(ds) / 216,
            wins=sum(d > 0 for d in ds),
            losses=sum(d < 0 for d in ds),
            ties=ds.count(0),
            headroom=sum(bounds) / 216,
            possible_wins=sum(d > 0 for d in bounds),
            interval=[samples[124], samples[-125]],
        )
    return out


def development():
    days, data = read()
    rng = Random(4801)
    return {s: prepare(data[s], days[:9], rng) for s in SITES}


def run():
    days, data = read()
    rng = Random(4802)
    blocks = [
        {s: prepare(data[s], days[i : i + 21], rng) for s in SITES}
        for i in range(9, 387, 21)
    ]
    sites = {s: summarize([block[s] for block in blocks]) for s in SITES}
    combined = summarize([block[s] for block in blocks for s in SITES])
    d = comparisons(blocks)
    core = dict(
        vote=d["vote"]["gain"] >= 0.02,
        reset=d["reset"]["gain"] >= 0.02,
        last=d["last"]["gain"] >= 0.01,
        wins=d["vote"]["wins"] >= 9,
        both=all(
            z["arms"]["recursive"]["hits"][-1] > z["arms"]["vote"]["hits"][-1]
            for z in sites.values()
        ),
    )
    practical = dict(ghi=d["ghi"]["gain"] >= 0.01, pooled=d["pooled"]["gain"] >= -0.01)
    return dict(
        development=development(),
        combined=combined,
        sites=sites,
        contrasts=d,
        core=core,
        practical=practical,
        adopt=all(core.values()) and all(practical.values()),
        outcome="positive" if all(core.values()) else "negative",
        calendar=days[9:],
        blocks=blocks,
    )


def render():
    return json.dumps(run(), indent=2, sort_keys=True)


if __name__ == "__main__":
    print(render())
