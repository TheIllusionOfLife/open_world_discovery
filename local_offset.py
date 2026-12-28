"""Prospective site-specific calibration of inherited stopping decisions."""

from collections import defaultdict
from itertools import combinations, groupby, permutations
import json
from pathlib import Path
from statistics import fmean
import sys

import pressure_budget as b
import pressure_note as n
import reading_price as c
import sounding_choice as x

IDS = (91285, 72201, 72357, 72597, 72712, 70261)
SITES = tuple((i, 2021, 2023) for i in IDS)
SHA = "a6095c412686c6d227e4128e3c7d856200059e5e612efd77952b2c2d49291da5"
PATH = x.ROOT / "igra_offset.csv"
S = 10**10
COSTS = tuple(round(p * S) for p in c.COSTS)
RIVALS = ("raw", "pooled", "wrong")


def pilot(rows):
    if len(rows) < 48:
        raise ValueError("insufficient calibration records")
    return [rows[(2 * i + 1) * len(rows) // 96] for i in range(48)]


def predict(h, ref):
    q, t, _ = c.predict(h, ref)
    return q, round(t * S)


def buy(value, delta, price):
    return value + delta > price


def calibrate(records, ref):
    y = []
    for date, h in pilot(records):
        q, t = predict(h, ref)
        saving = x.loss(h, x.Q[q]) - b.both(h)
        y.append(dict(day=date, q=q, forecast=t, realized=saving))
    return round(fmean(r["realized"] - r["forecast"] / S for r in y) * S), y


def ranking(matrix):
    k = range(len(matrix))
    reference = fmean(matrix[i][i] for i in k)
    values = [
        fmean(row[j] for row, j in zip(matrix, p, strict=True)) for p in permutations(k)
    ]
    return sum(v <= reference + 1e-10 for v in values), sum(
        abs(v - reference) <= 1e-10 for v in values
    )


def wrong(loss, j):
    return fmean(v for i, v in enumerate(loss) if i != j)


def ceiling(points):
    """Ex-post best net saving by a common offset across all three prices."""
    total = best = 0
    for _, g in groupby(sorted(points), key=lambda t: t[0]):
        total += sum(v for _, v in g)
        best = max(best, total)
    return best / len(points)


def gate(gains, rank):
    return rank <= 36 and all(
        fmean(g[k] for g in gains) >= 0.005 and sum(g[k] > 0 for g in gains) >= 4
        for k in RIVALS
    )


def deploy(sample, ref, offsets, index):
    pooled = round(fmean(offsets))
    choices = []
    for d, h in sample:
        q, t = predict(h, ref)
        # Lock each alternative separately before looking at its payoff.
        purchases = [[buy(t, z, p) for z in (*offsets, pooled, 0)] for p in COSTS]
        first = x.loss(h, x.Q[q])
        choices.append(
            dict(
                day=d,
                q=q,
                forecast=t,
                base=first,
                saving=first - b.both(h),
                buy=purchases,
            )
        )
    # Evaluation only: condition reassignment on initial choice, price and month.
    groups = defaultdict(list)
    for r in choices:
        groups[r["day"][:6], r["q"]].append(r)
    cond = {
        k: [fmean(r["buy"][j][index] for r in g) for j in range(3)]
        for k, g in groups.items()
    }
    stats = []
    for j, p in enumerate(COSTS):
        dif = []
        changes = []
        for r in choices:
            v = r["buy"][j]
            changes.append(v[index] != v[-1])
            dif.append((int(v[index]) - int(v[-1])) * (r["saving"] - p / S))
        stats.append(
            dict(
                price=p / S,
                buys=[
                    sum(r["buy"][j][k] for r in choices)
                    for k in range(len(offsets) + 2)
                ],
                mixed_days=sum(len(groups[k]) for k, z in cond.items() if 0 < z[j] < 1),
                changed=sum(changes),
                win=sum(t > 0 for t in dif),
                lose=sum(t < 0 for t in dif),
                tie=sum(t == 0 for t in dif),
                gain=fmean(dif),
            )
        )
    pairs = []
    for r in choices:
        match = cond[r["day"][:6], r["q"]]
        scores = []
        for p, v, prob in zip(COSTS, r["buy"], match, strict=True):
            net = r["saving"] - p / S
            pairs.append((p - r["forecast"], net))
            scores.append([r["base"] - a * net for a in [*v, prob]])
        vec = list(map(fmean, zip(*scores, strict=True)))
        r["donors"] = vec[:-3]
        r["loss"] = dict(
            own=vec[index],
            pooled=vec[-3],
            raw=vec[-2],
            matched=vec[-1],
            wrong=wrong(vec[:-3], index),
        )
    loss = x.mean_maps([r["loss"] for r in choices])
    gain = {k: loss[k] - loss["own"] for k in RIVALS}
    matrix = list(map(fmean, zip(*(r.pop("donors") for r in choices), strict=True)))
    bias = fmean(r["forecast"] / S - r["saving"] for r in choices)
    floor = fmean(r["base"] for r in choices) - ceiling(pairs)
    return (
        dict(
            n=len(sample),
            loss=loss,
            gain=gain,
            prices=stats,
            base_bias=bias,
            new_bias=bias + offsets[index] / S,
            break_even=gain["raw"] * len(choices) / 432,
            best_loss=floor,
            max_gain={k: loss[k] - floor for k in RIVALS},
        ),
        matrix,
        choices,
    )


def study(groups, ref, cutoff):
    # All local pilots end before deployment. No deployment target enters an offset.
    fits = [calibrate([(d, h) for d, h in g if d[:4] == cutoff], ref) for g in groups]
    offsets = [t for t, y in fits]
    out = []
    grid = []
    records = []
    for i, g in enumerate(groups):
        sample = [(d, h) for d, h in g if d[:4] > cutoff]
        if not sample:
            raise ValueError("missing deployment")
        info, arm, rows = deploy(sample, ref, offsets, i)
        out.append(dict(**info, pilot=len(fits[i][1])))
        grid.append(arm)
        records.append(rows)
    rank, ties = ranking(grid)
    gains = [z["gain"] for z in out]
    summary = dict(
        passed=gate(gains, rank),
        offsets=offsets,
        pooled=round(fmean(offsets)),
        rank=rank,
        ties=ties,
        loss=x.mean_maps([s["loss"] for s in out]),
        gain=x.mean_maps(gains),
        wins={k: sum(g[k] > 0 for g in gains) for k in RIVALS},
        omit=[x.mean_maps(gains[:i] + gains[i + 1 :]) for i in range(len(gains))],
        max_gain=x.mean_maps([s["max_gain"] for s in out]),
    )
    return dict(
        summary=summary,
        site=out,
        table=grid,
        calibration=[z for _, z in fits],
        records=records,
    )


def run():
    ref = b.source(x.load()[0])
    r = study(x.read(PATH, SHA, SITES), ref, "2021")
    blocks = []
    for site in r["records"]:
        months = x.blocks(site, "own", RIVALS)
        for y in (2022, 2023):
            for m in range(1, 13):
                months.setdefault(
                    f"{y}{m:02d}", dict(n=0, sums=dict.fromkeys(RIVALS, 0))
                )
        blocks.append(months)
    r["summary"]["ci"] = x.intervals(blocks, 38120, RIVALS)
    return x.package(r)


def development():
    """The eight historical sites have different years. Reindex the two years for each."""
    src, _, *groups = x.load()
    for t in (n, b, c):
        groups += x.read(t.PATH, t.SHA, t.SITES)
    ref = b.source(src)
    staged = []
    for sample in groups:
        start = int(sample[0][0][:4])
        staged.append([(str(2000 + int(d[:4]) - start) + d[4:], h) for d, h in sample])
    # Cache only forecasts from the previous sites, not deployment outcomes of this trial.
    train = []
    test = []
    for sample in staged:
        train.append(calibrate([(d, h) for d, h in sample if d[:4] == "2000"], ref)[0])
        visits = []
        for d, h in sample:
            if d[:4] == "2001":
                q, t = predict(h, ref)
                visits.append((t, x.loss(h, x.Q[q]) - b.both(h)))
        test.append(visits)
    sub = []
    for ids in combinations(range(8), 6):
        offsets = []
        days = []
        for i in ids:
            offsets.append(train[i])
            days.append(test[i])
        pooled = round(fmean(offsets))
        matrix = []
        gains = []
        for j, rows in enumerate(days):

            def value(rows, delta):
                return fmean(
                    (p / S - y) * buy(t, delta, p) for t, y in rows for p in COSTS
                )

            z = [value(rows, o) for o in offsets]
            matrix.append(z)
            gains.append(
                dict(
                    raw=value(rows, 0) - z[j],
                    pooled=value(rows, pooled) - z[j],
                    wrong=wrong(z, j) - z[j],
                )
            )
        rank, ties = ranking(matrix)
        sub.append((gate(gains, rank), rank, ties))
    return dict(
        subsets=len(sub),
        passed=sum(p for p, r, t in sub),
        top=sum(r <= 36 for p, r, t in sub),
        unique=sum(t == 1 for p, r, t in sub),
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        for args in SITES:
            for row in x.profiles(Path(sys.argv[2]), *args, hour=0):
                print(row)
    elif sys.argv[1:2] == ["--development"]:
        print(json.dumps(development()))
    else:
        print(json.dumps(run(), separators=(",", ":")))
