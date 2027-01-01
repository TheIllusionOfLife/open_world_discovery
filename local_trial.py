"""Can two hours proposed by peers guide a short field trial at another building?"""

from collections import Counter, defaultdict
import csv
from datetime import date, timedelta
from fractions import Fraction as F
import json
from math import comb
from pathlib import Path
from random import Random
import sys

import calibration_days as c
import use_match as u

ARCHIVE = c.ARCHIVE.with_name("trial_hours.csv")
PIN = "4d5c939ca23b3ebef8a12a330fbd5799f25badfe26db4a672dbc9de10e1944fb"
MAIN = ("copy", "perm")
PRIVATE = ("two", "random2", "five", "random5")
OTHERS = (*MAIN, "runner", *PRIVATE, "oracle")
ARMS = ("trial", *OTHERS)
FIVE = tuple(h for h in c.ORDER if h in (7, 9, 13, 15, 19))


def dates(dev):
    first = date(2016, 9, 5) if dev else date(2017, 9, 4)
    return [str(first + timedelta(days=i)) for i in range(16) if i % 7 < 5]


def assign(names):
    by_site = defaultdict(list)
    for name in names:
        by_site[c.site(name)].append(name)
    for s in sorted(by_site):
        ids = sorted(by_site[s])
        Random("462/" + s).shuffle(ids)
        for j, name in enumerate(ids):
            yield name, "donor" if j < len(ids) // 5 else "local"


def extract(electricity, metadata):
    u.verify(electricity, c.SOURCE)
    u.verify(metadata, u.META)
    with metadata.open() as f:
        labels = {
            r["building_id"]: r["primaryspaceusage"].strip() for r in csv.DictReader(f)
        }
    with electricity.open() as f:
        rows = csv.reader(f)
        cols = {v: i for i, v in enumerate(next(rows)) if i}
        roles = dict(assign(cols))
        wanted = defaultdict(list)
        for name, role in roles.items():
            ds = dates(c.site(name) in c.DEV)
            for d in ds[:1] if role == "donor" else ds[1:]:
                wanted[d].append(name)
        profiles = defaultdict(list)
        for row in rows:
            stamp = row[0]
            if stamp[:10] in wanted and int(stamp[11:13]) in c.HOURS:
                for name in wanted[stamp[:10]]:
                    profiles[name].append((stamp, c.reading(row[cols[name]])))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    for name, role in roles.items():
        values = [v for _, v in sorted(profiles[name])]
        if len(values) != (12 if role == "donor" else 132):
            raise ValueError("incomplete timestamp grid")
        writer.writerow(
            [name, labels[name], role, *(["-"] if None in values else values)]
        )


def cohort(rows, *, mask=False):
    raw = {}
    for name, label, role, *values in rows:
        if name in raw:
            raise ValueError("duplicate ID")
        raw[name] = label, role, values
    pools = defaultdict(lambda: ({}, {}))
    stats = defaultdict(lambda: dict(total=0, blank=0, missing=0, unused=0, groups=0))
    for name, role in assign(raw):
        s = c.site(name)
        label, actual, values = raw[name]
        if role != actual:
            raise ValueError("unexpected role")
        row = stats[s]
        row["total"] += 1
        if not label:
            row["blank"] += 1
            continue
        if values == ["-"]:
            row["missing"] += 1
            continue
        if len(values) != (12 if role == "donor" else 132):
            raise ValueError("wrong reading count")
        row["unused"] += 1
        teachers, clients = pools[s, label]
        xs = list(map(int, values[:12] if mask else values))
        if role == "donor":
            teachers[name] = xs
        else:
            clients[name] = [xs[i : i + 12] for i in range(0, len(xs), 12)]
    sites = defaultdict(list)
    for (s, _), (teachers, clients) in pools.items():
        a, b = list(teachers.items()), list(clients.items())
        for i in range(min(len(a) // 2, len(b) // 8)):
            stats[s]["groups"] += 1
            stats[s]["unused"] -= 10
            sites[s].append((dict(a[2 * i : 2 * i + 2]), dict(b[8 * i : 8 * i + 8])))
    return dict(stats), dict(sites)


def menu(teachers):
    loss = dict(zip(c.ORDER, c.total(teachers), strict=True))
    first = min(c.ORDER, key=loss.get)
    rest = [h for h in c.ORDER if h != first]

    def marginal(h):
        return sum(
            max(0, t[h // 2] - max(t[5], t[first // 2])) for t in teachers
        ), -loss[h]

    return first, max(rest, key=marginal), min(rest, key=loss.get)


def pick(day, hours):
    return max(hours, key=lambda h: day[h // 2])


def plan(teachers, clients):
    a, b, r = menu(list(teachers.values()))
    actions = {}
    ties = 0
    for name, days in clients.items():
        x = days[0]
        ties += x[a // 2] == x[b // 2]
        actions[name] = dict(
            trial=pick(x, (a, b)),
            runner=pick(x, (a, r)),
            two=pick(x, (15, 19)),
            five=pick(x, FIVE),
        )
    k = sum(v["trial"] == b for v in actions.values())
    return dict(
        teachers=list(teachers), menu=[a, b, r], actions=actions, switch=k, tie=ties
    )


def screen(plans):
    """Use availability and decisions only, before computing any test losses."""
    ns = len(plans)
    copy = sum(any(g["switch"] > 0 for g in groups) for groups in plans.values())
    perm = sum(any(0 < g["switch"] < 8 for g in groups) for groups in plans.values())
    return dict(
        sites=ns,
        copy=copy,
        perm=perm,
        eligible=ns >= 6 and 2 * min(copy, perm) > ns,
        switches={s: [g["switch"] for g in groups] for s, groups in plans.items()},
    )


def uniform(day, held, k):
    # For rank i to win a random k-set, the remaining k-1 must rank lower.
    ranked = sorted(c.ORDER, key=lambda h: -day[h // 2])
    return F(
        sum(comb(10 - i, k - 1) * held[c.INDEX[h]] for i, h in enumerate(ranked)),
        comb(11, k),
    )


def score(clients, group):
    a, b, r = group["menu"]
    k = group["switch"]
    results = []
    held = {}
    counts = Counter(switch=k, tie=group["tie"], distinct=int(b != r))
    for name, days in clients.items():
        y = held[name] = c.total(days[1:])
        actions = group["actions"][name]
        row = {arm: y[c.INDEX[h]] for arm, h in actions.items()}
        left, right = y[c.INDEX[a]], y[c.INDEX[b]]
        row.update(
            copy=left,
            perm=F((8 - k) * left + k * right, 8),
            oracle=min(left, right),
            random2=uniform(days[0], y, 2),
            random5=uniform(days[0], y, 5),
        )
        counts["improved"] += row["trial"] < left
        counts["harmful"] += row["trial"] > left
        counts["outside"] += row["oracle"] > row["five"]
        results.append(row)
    return results, counts, held


def average(rows):
    denom = len(rows) * u.UNIT
    means = {a: F(sum(row[a] for row in rows), denom) for a in ARMS}
    helpful = {
        a: F(sum(max(0, row[a] - row["trial"]) for row in rows), denom) for a in OTHERS
    }
    return means, helpful


def floats(xs):
    return {k: float(v) for k, v in xs.items()}


def experiment(sites, *, support=False, development=False):
    plans = {s: [plan(*group) for group in groups] for s, groups in sites.items()}
    feasibility = screen(plans)
    if development and set(sites) != c.DEV:
        raise ValueError("expected the three development sites")
    if support or (not feasibility["eligible"] and not development):
        return dict(support=feasibility, decision=None)
    totals = Counter()
    records = {}
    costs = {}
    ceilings = {}
    for s, groups in sites.items():
        rows = []
        log = []
        counts = Counter()
        for (_, clients), g in zip(groups, plans[s], strict=True):
            results, n, held = score(clients, g)
            rows.extend(results)
            counts.update(n)
            log.append(g | dict(held=held))
        costs[s], ceilings[s] = average(rows)
        records[s] = dict(
            means=floats(costs[s]),
            helpful=floats(ceilings[s]),
            counts=counts,
            groups=log,
        )
        totals.update(counts)
    n = len(sites)
    rng = Random(4623)
    draws = [rng.choices(range(n), k=n) for _ in range(5000)]
    means = {a: sum(x[a] for x in costs.values()) / n for a in ARMS}
    helpful = {a: sum(x[a] for x in ceilings.values()) / n for a in OTHERS}
    contrasts = {
        a: u.contrast([x[a] - x["trial"] for x in costs.values()], draws)
        for a in OTHERS
    }
    contrasts["five_vs_oracle"] = u.contrast(
        [x["five"] - x["oracle"] for x in costs.values()], draws
    )
    need = means["trial"] + F(1, 1000)
    primary = all(means[a] >= need and 2 * contrasts[a]["wins"] > n for a in MAIN)
    flags = dict(
        primary=primary,
        practical=primary and all(means[a] >= need for a in PRIVATE),
        complementary=means["runner"] >= need,
    )
    m = sum(map(len, sites.values()))
    budget = dict(
        groups=m,
        clients=m * 8,
        field_reads=m * 40,
        teacher_reads=m * 24,
        trial_reads=m * 16,
        used_tags=m * 10,
        bits=m * 8,
        queries=m * 8 * 20,
        scoring=m * 8 * 120,
    )
    return dict(
        support=feasibility,
        decision=None if development else flags,
        budget=budget,
        counts=totals,
        means=floats(means),
        helpful=floats(helpful),
        contrasts=contrasts,
        site_order=list(sites),
        hours=c.ORDER,
        sites=records,
    )


def study(dev=False, *, support=False):
    u.verify(ARCHIVE, PIN)
    with ARCHIVE.open() as f:
        stats, sites = cohort(
            (r for r in csv.reader(f) if (c.site(r[0]) in c.DEV) == dev), mask=support
        )
    return experiment(sites, support=support, development=dev) | dict(
        cohort=stats, dates=dates(dev), all_tags=sum(r["total"] for r in stats.values())
    )


def render():
    s = study()
    records = s.pop("sites", {})
    return (
        json.dumps(s, indent=2)[:-2]
        + ',\n  "sites": {\n'
        + ",\n".join(
            "    " + json.dumps(k) + ": " + json.dumps(v, separators=(",", ":"))
            for k, v in records.items()
        )
        + "\n  }\n}"
    )


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--extract":
        extract(Path(sys.argv[2]), Path(sys.argv[3]))
    elif sys.argv[1:] == ["--support"]:
        print(json.dumps(study(support=True)["support"]))
    elif len(sys.argv) == 1:
        print(render())
    else:
        raise SystemExit(
            "usage: local_trial.py [--support | --extract electricity.csv metadata.csv]"
        )
