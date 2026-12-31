"""Two distributed threshold reports before buying a fifth pressure reading."""

from collections import defaultdict
from itertools import product
import json
from random import Random
from statistics import fmean

import local_offset as targets
import sounding_choice as x

BASIS = ("parallel", "fixed", "replay")
ARMS = ("live", *BASIS, "month", "slope", "oracle")


def features(pair):
    a, b = pair
    return a, b, a - b, 0


def codes(pairs):
    for j, col in enumerate(list(zip(*(features(pair) for pair in pairs)))[:3]):
        ranked = sorted(col)
        for k in range(1, 10):
            yield j, ranked[len(col) * k // 10]
    yield 3, 0


def bit(rule, pair):
    j, t = rule
    return int(features(pair)[j] > t)


def select(policy, anchors):
    low = bit(policy["lower"], anchors[:2])
    high = bit(policy["upper"][low], anchors[2:])
    return policy["decode"][low][high]


def branch_costs(low, high, errors):
    costs = [[0.0, 0.0] for _ in range(4)]
    for a, b, (u, v) in zip(low, high, errors, strict=True):
        group = costs[a * 2 + b]
        group[0] += u
        group[1] += v
    choices = [int(round(y, 9) < round(x, 9)) for x, y in costs]
    selected = [pair[q] for pair, q in zip(costs, choices, strict=True)]
    return [(sum(selected[i : i + 2]), choices[i : i + 2]) for i in (0, 2)]


def fit(train):
    values, losses = zip(*train, strict=True)
    lower = [a[:2] for a in values]
    upper = [a[2:] for a in values]
    options = list(codes(upper))
    highs = [[bit(rule, pair) for pair in upper] for rule in options]
    out = {}
    for down in codes(lower):
        low = [bit(down, pair) for pair in lower]
        bank = [branch_costs(low, high, losses) for high in highs]
        for i, j in product(range(len(options)), repeat=2):
            # Both designs use a learned decoder, not a vote or fixed tie rule.
            (e, u), (f, v) = bank[i][0], bank[j][1]
            total = round(e + f, 9)
            for label in ("live", "parallel") if i == j else ("live",):
                if label not in out or total < out[label]["total"]:
                    out[label] = dict(
                        total=total,
                        error=total / len(train),
                        lower=down,
                        upper=[options[i], options[j]],
                        decode=[u, v],
                        ties=1,
                    )
                elif total == out[label]["total"]:
                    out[label]["ties"] += 1
    average = [fmean(a) for a in zip(*losses)]
    out["fixed"] = int(round(average[1], 9) < round(average[0], 9))
    return out


def replay(actions, fixed):
    return [fixed] + actions[:-1]


def shuffle_loss(months, actions, errors):
    groups = defaultdict(list)
    for month, a in zip(months, actions, strict=True):
        groups[month].append(a)
    rates = {k: fmean(v) for k, v in groups.items()}
    return [
        (1 - rates[m]) * u + rates[m] * v
        for m, (u, v) in zip(months, errors, strict=True)
    ]


def training(source):
    return [(x.anchors(h), tuple(x.loss(h, q) for q in x.Q)) for _, h in source]


def evaluate(data, model):
    anchors, errors = zip(*training(data), strict=True)
    months = [day[:6] for day, _ in data]
    plans = {a: [select(model[a], h) for h in anchors] for a in ("live", "parallel")}
    plans.update(
        fixed=[model["fixed"]] * len(data),
        replay=replay(plans["live"], model["fixed"]),
        slope=[x.slope(h) for h in anchors],
        oracle=[int(v < u) for u, v in errors],
    )
    losses = {
        name: [z[q] for z, q in zip(errors, policy, strict=True)]
        for name, policy in plans.items()
    }
    losses["month"] = shuffle_loss(months, plans["live"], errors)
    mae = {a: fmean(losses[a]) for a in ARMS}
    mae["hindsight_fixed"] = min(map(fmean, zip(*errors)))
    gaps = {}
    for arm in BASIS:
        idx = [i for i, (a, b) in enumerate(zip(plans["live"], plans[arm])) if a != b]
        gains = [losses[arm][i] - losses["live"][i] for i in idx]
        gaps[arm] = dict(
            n=len(idx),
            wins=sum(d > 0 for d in gains),
            losses=sum(d < 0 for d in gains),
            gain=mae[arm] - mae["live"],
            bound=sum(map(abs, gains)) / len(data),
            headroom=mae[arm] - mae["oracle"],
        )
    blocks = defaultdict(list)
    for i, m in enumerate(months):
        blocks[m].append(i)
    sums = {
        m: (
            len(ids),
            *[sum(losses[a][i] - losses["live"][i] for i in ids) for a in BASIS],
            *[sum(losses[a][i] for i in ids) for a in ARMS],
        )
        for m, ids in blocks.items()
    }
    return dict(
        n=len(data),
        mae=mae,
        counts_200={a: sum(p) for a, p in plans.items()},
        gaps=gaps,
    ), sums


def intervals(stations):
    months = sorted(set().union(*stations))
    blank = (0,) * (1 + len(BASIS) + len(ARMS))
    rows = [[s.get(m, blank) for m in months] for s in stations]
    rng = Random(4601)
    results = [[] for _ in rows]
    pooled = []
    for _ in range(3000):
        draw = rng.choices(range(len(months)), k=len(months))
        totals = [
            [sum(c) for c in zip(*(row[i] for i in draw), strict=True)] for row in rows
        ]
        means = [[v / n for v in cols] for n, *cols in totals]
        for samples, sample in zip(results, means, strict=True):
            samples.append(sample)
        pooled.append(list(map(fmean, zip(*means, strict=True))))

    def summarize(samples):
        intervals = [
            [xs[74], xs[-75]] for xs in map(sorted, zip(*samples, strict=True))
        ]
        return dict(
            zip(BASIS, intervals[: len(BASIS)], strict=True),
            mae=dict(zip(ARMS, intervals[len(BASIS) :], strict=True)),
        )

    return summarize(pooled), list(map(summarize, results))


def development():
    src = x.load()[0]
    model = fit(training([(day, h) for day, h in src if day < "20140101"]))
    validation = [(day, h) for day, h in src if day >= "20140101"]
    return dict(model=model, validation=evaluate(validation, model)[0])


def bounds(stations):
    return {a: fmean(s["gaps"][a]["bound"] for s in stations) for a in BASIS}


def run():
    pilot = development()
    model = fit(training(x.load()[0]))
    stations, month_stats = zip(
        *(
            evaluate(data, model)
            for data in x.read(targets.PATH, targets.SHA, targets.SITES)
        )
    )
    pooled, by_station = intervals(month_stats)
    avg = {a: fmean(t["mae"][a] for t in stations) for a in stations[0]["mae"]}
    gains = {a: avg[a] - avg["live"] for a in BASIS}
    checks = {
        a: gains[a] >= margin
        for a, margin in zip(BASIS, [0.03, 0.05, 0.05], strict=True)
    }
    checks["stations"] = sum(t["gaps"]["parallel"]["gain"] > 0 for t in stations) >= 4
    return dict(
        pilot=pilot,
        model=model,
        mae=avg,
        bounds=bounds(stations),
        gains=gains,
        intervals=pooled,
        station_intervals=dict(zip(targets.IDS, by_station, strict=True)),
        stations=dict(zip(targets.IDS, stations, strict=True)),
        checks=checks,
        outcome="positive" if all(checks.values()) else "negative",
    )


def render():
    return json.dumps(run(), sort_keys=True, indent=2)


if __name__ == "__main__":
    print(render())
