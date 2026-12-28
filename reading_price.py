"""Independent stop decisions with a specified penalty per additional measurement."""

from collections import defaultdict
from itertools import groupby
from pathlib import Path
import json
from statistics import fmean
import sys
import pressure_budget as b
import sounding_choice as x

SITES = ((72210, 2024, 2025), (72518, 2024, 2025))
PATH = x.ROOT / "igra_price.csv"
SHA = "0956a39f182560f2fd87337027d8908c8d2ab3402ae31e2235238a544e14394e"
COSTS = (0.25, 0.75, 1.25)
RIVALS = ("V4", "blind", "constant", "matched")


def predict(h, ref):
    q, est = b.priorities(h, ref)
    return q, round(est["V5"], 10), round(est["V4"], 10)


def decision(v, u, price):
    return dict(V5=v > price, V4=u > price, blind=v > 0.75)


def partition(keys):
    g = defaultdict(list)
    for i, k in enumerate(keys):
        g[k].append(i)
    return g


def tuned(score, net, keys):
    """Best net gain and best excess over each prefix's own reassignment."""
    avg = {k: fmean(net[i] for i in g) for k, g in partition(keys).items()}
    total = excess = best = best_excess = 0
    indices = sorted(range(len(net)), key=score.__getitem__, reverse=True)
    for _, tied in groupby(indices, key=score.__getitem__):
        for i in tied:
            total += net[i]
            excess += net[i] - avg[keys[i]]
        best = max(best, total)
        best_excess = max(best_excess, excess)
    return best / len(net), best_excess / len(net)


def compare(rows, p):
    # Retrospective controls use the sealed responses after all actions are locked.
    net = [r["saving"] - p for r in rows]
    ids = [(r["day"][:6], r["q"]) for r in rows]
    groups = partition(ids)
    buys = [r["buy"][str(p)]["V5"] for r in rows]
    rate = {key: fmean(buys[i] for i in g) for key, g in groups.items()}
    base = fmean(r["initial"] for r in rows)
    best, matched_ceiling = tuned([r["V5"] for r in rows], net, ids)
    constant = fmean(net) > 0
    losses = []
    for r, k, v in zip(rows, ids, net, strict=True):
        actions = dict(
            **r["buy"][str(p)],
            constant=constant,
            all=1,
            none=0,
            matched=rate[k],
            oracle=int(v > 0),
        )
        losses.append({j: r["initial"] - a * v for j, a in actions.items()})
    z = x.mean_maps(losses)
    capacity = {k: z[k] - (base - best) for k in RIVALS}
    capacity["matched"] = matched_ceiling
    stats = dict(
        price=p,
        n=sum(buys),
        rate=fmean(buys),
        raw=z["V5"] - p * fmean(buys),
        loss=z,
        regret=z["V5"] - (base - best),
        ceiling=capacity,
        below=sum(t and v < 0 for t, v in zip(buys, net, strict=True)),
        missed=sum(not t and v > 0 for t, v in zip(buys, net, strict=True)),
        groups=len(groups),
        singletons=sum(len(g) == 1 for g in groups.values()),
        mixed=sum(0 < v < 1 for v in rate.values()),
        mixed_days=sum(0 < rate[k] < 1 for k in ids),
    )
    return stats, losses


def evaluate(sample, ref):
    records = []
    for day, h in sample:
        q, v, u = predict(h, ref)
        buy = {str(p): decision(v, u, p) for p in COSTS}
        first = x.loss(h, x.Q[q])
        records.append(
            dict(
                day=day,
                q=q,
                V5=v,
                V4=u,
                buy=buy,
                initial=first,
                saving=first - b.both(h),
            )
        )
    stats, out = zip(*(compare(records, p) for p in COSTS), strict=True)
    for r, y in zip(records, zip(*out, strict=True), strict=True):
        r["loss"] = x.mean_maps(y)
    loss = x.mean_maps([p["loss"] for p in stats])
    return dict(
        n=len(records),
        prices=stats,
        loss=loss,
        gain={k: loss[k] - loss["V5"] for k in RIVALS},
        regret=fmean(p["regret"] for p in stats),
        reduction=stats[0]["rate"] - stats[-1]["rate"],
        bias=fmean(r["V5"] - r["saving"] for r in records),
        ceiling=x.mean_maps([p["ceiling"] for p in stats]),
    ), records


def gate(sites):
    g = x.mean_maps([s["gain"] for s in sites])
    return all(
        g[k] >= 0.03 and min(s["gain"][k] for s in sites) > 0 for k in RIVALS
    ) and all(s["reduction"] >= 0.25 and s["regret"] <= 0.03 for s in sites)


def calendar(rows):
    """Keep the common 24-month sampling frame, including empty site-months."""
    observed = x.blocks(rows, "V5", RIVALS)
    for year in (2024, 2025):
        for month in range(1, 13):
            observed.setdefault(
                f"{year}{month:02d}", dict(n=0, sums=dict.fromkeys(RIVALS, 0))
            )
    return observed


def run():
    ref = b.source(x.load()[0])
    sites, rows = zip(
        *(evaluate(z, ref) for z in x.read(PATH, SHA, SITES)), strict=True
    )
    blocks = [calendar(z) for z in rows]
    return x.package(
        dict(
            summary=dict(
                passed=gate(sites),
                gain=x.mean_maps([z["gain"] for z in sites]),
                loss=x.mean_maps([z["loss"] for z in sites]),
                regret=[s["regret"] for s in sites],
                reduction=[s["reduction"] for s in sites],
                bias=[s["bias"] for s in sites],
                ceiling=x.mean_maps([s["ceiling"] for s in sites]),
                ci=x.intervals(blocks, 38119, RIVALS),
            ),
            sites=sites,
            records=rows,
        )
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        for args in SITES:
            for row in x.profiles(Path(sys.argv[2]), *args):
                print(row)
    else:
        print(json.dumps(run(), separators=(",", ":")))
