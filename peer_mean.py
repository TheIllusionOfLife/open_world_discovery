"""An average before choosing versus the expected outcome of an individual choice."""

from collections import Counter
import csv
from datetime import date, timedelta
from fractions import Fraction as F
import json
from pathlib import Path
from random import Random
from statistics import mean
import sys

import calibration_days as c
import use_match as u

ARCHIVE = c.ARCHIVE.with_name("peer_hours.csv")
PIN = "8d0a6e634f00df423f0d5849e7b18863cc7d276cb86e37bb05e5a1e4d25ff3cb"
MAIN = ("single", "coverage", "shuffle")
REST = ("all", *u.PRIVATE)
ARMS = (*MAIN, *REST)


def dates(dev):
    start = date(2016, 6, 6) if dev else date(2017, 6, 5)
    return [str(start + timedelta(days=i)) for i in range(18) if i % 7 < 5]


def shuffles(site, n):
    rng = Random("4612/" + site)
    for _ in range(64):
        order = list(range(n))
        rng.shuffle(order)
        yield order


def pool(local, vectors):
    # Give the entire group one day of influence regardless of its membership.
    if not vectors:
        return c.ORDER[local.index(min(local))]
    combined = [
        2 * len(vectors) * x + sum(col)
        for x, col in zip(local, zip(*vectors, strict=True), strict=True)
    ]
    return c.ORDER[combined.index(min(combined))]


def plan(site, teachers, history):
    labels = [label for label, _ in teachers.values()]
    vectors = [c.total(days) for _, days in teachers.values()]
    orders = list(shuffles(site, len(labels)))
    plans = {}
    for name, (label, days) in history.items():
        own, _ = u.choices(days, [])
        local = c.total(days[2:])
        indices = [j for j, t in enumerate(labels) if label and label == t]
        whole = pool(local, vectors)
        selected = [vectors[j] for j in indices]
        plans[name] = dict(
            **own,
            pool=pool(local, selected),
            single=[pool(local, [v]) for v in selected],
            coverage=whole if indices else own["loss"],
            all=whole,
            shuffle=[
                pool(local, [vectors[perm[j]] for j in indices]) for perm in orders
            ],
        )
    return plans


def prepare(sites):
    return {
        k: plan(k, t, {i: (label, days[:4]) for i, (label, days) in b.items()})
        for k, (t, b) in sites.items()
    }


def support(plans):
    recipients = [r for rows in plans.values() for r in rows.values()]

    def can_change(r):
        return any(h != r["pool"] for h in r["single"])

    n = len(recipients)
    return dict(
        sites=len(plans),
        learners=n,
        support_sites=sum(
            any(can_change(r) for r in rows.values()) for rows in plans.values()
        ),
        multi_sites=sum(
            any(len(r["single"]) >= 2 for r in rows.values()) for rows in plans.values()
        ),
        multiplicity=dict(
            sorted(Counter(str(len(r["single"])) for r in recipients).items())
        ),
        able=sum(map(can_change, recipients)),
        unanimous=sum(
            bool(r["single"]) and len(set(r["single"])) == 1 for r in recipients
        ),
        references=sum(len(r["single"]) for r in recipients),
        field_reads=48 * n,
        queries=20 * n,
        scoring=120 * n,
    )


def load(dev):
    u.verify(ARCHIVE, PIN)
    with ARCHIVE.open() as stream:
        return u.cohort(
            (r for r in csv.reader(stream) if (c.site(r[0]) in c.DEV) == dev), seed=461
        )


def screen(dev):
    return support(prepare(load(dev)[1]))


def score(actions, y):
    result = {}
    for a, v in actions.items():
        if isinstance(v, list):
            choices = v or [actions["loss"]]
            result[a] = F(sum(y[c.INDEX[h]] for h in choices), len(choices) * u.UNIT)
        else:
            result[a] = F(y[c.INDEX[v]], u.UNIT)
    return result


def experiment(sites):
    plans = prepare(sites)
    use = support(plans)
    n = len(sites)
    if not n:
        return {"decision": None, "usage": use}
    stats, records = {}, {}
    for k, (teachers, students) in sites.items():
        rows = []
        details = {}
        for name, (_, days) in students.items():
            y = c.total(days[4:])
            plan_k = plans[k][name]
            rows.append(score(plan_k, y))
            details[name] = dict(choices=plan_k, held=y)
        stats[k] = {a: mean(r[a] for r in rows) for a in (*ARMS, "pool")}
        records[k] = dict(
            teachers=list(teachers),
            means={a: float(x) for a, x in stats[k].items()},
            helpful={
                a: float(mean(max(0, r[a] - r["pool"]) for r in rows)) for a in ARMS
            },
            improved=sum(r["pool"] < r["loss"] for r in rows),
            harmed=sum(r["pool"] > r["loss"] for r in rows),
            best_switch=float(
                mean(r["fullhigh"] - min(r["pool"], r["loss"]) for r in rows)
            ),
            students=details,
        )
    means = {a: mean(r[a] for r in stats.values()) for a in (*ARMS, "pool")}
    rng = Random(4613)
    draws = [rng.choices(range(n), k=n) for _ in range(5000)]
    contrasts = {
        a: u.contrast([r[a] - r["pool"] for r in stats.values()], draws) for a in ARMS
    }
    decision = None
    if n >= 6 and use["multi_sites"] >= 3 and 2 * use["support_sites"] > n:
        margin = means["pool"] + F(1, 1000)
        main = (
            all(means[a] >= margin for a in MAIN)
            and 2 * contrasts["single"]["wins"] > n
        )
        decision = dict(
            collective=main, practical=main and all(means[a] >= margin for a in REST)
        )
    return dict(
        decision=decision,
        means={a: float(x) for a, x in means.items()},
        usage=use,
        contrasts=contrasts,
        sites=records,
        site_order=list(sites),
        hours=c.ORDER,
    )


def study(dev=False):
    stats, sites = load(dev)
    return experiment(sites) | dict(cohort=stats, dates=dates(dev))


def render():
    s = study()
    groups = s.pop("sites", {})
    return (
        json.dumps(s, indent=2)[:-2]
        + ',\n  "sites": {\n'
        + ",\n".join(
            "    " + json.dumps(k) + ": " + json.dumps(v, separators=(",", ":"))
            for k, v in groups.items()
        )
        + "\n  }\n}"
    )


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--extract":
        u.extract(Path(sys.argv[2]), Path(sys.argv[3]), seed=461, calendar=dates)
    elif sys.argv[1:] == ["--support"]:
        print(json.dumps(screen(False)))
    elif len(sys.argv) == 1:
        print(render())
    else:
        raise SystemExit(
            "usage: peer_mean.py [--support | --extract electricity.csv metadata.csv]"
        )
