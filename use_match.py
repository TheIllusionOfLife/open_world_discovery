"""Does a known building use identify a useful single teacher for peak search?"""

from collections import defaultdict
import csv
from datetime import date, timedelta
from fractions import Fraction as F
from hashlib import file_digest
import json
from pathlib import Path
from random import Random
import sys

import calibration_days as c

META = "992d0b29f24f96ad4332bc4dbb534b7bdd7dd2689aad093f94e93068ecddca02"
ARCHIVE = c.ARCHIVE.with_name("use_hours.csv")
PIN = "d132af98292af19ba5453d5ee4bd9ba71d85f9d43cf3ebaf276831a52b638f4f"
MATCH = ("random", "coverage", "permutation")
PRIVATE = ("loss", "high", "full", "fullhigh", "common")
ARMS = (*MATCH, *PRIVATE)
UNIT = 10 * c.SCALE


def dates(dev):
    start = date(2016, 4, 4) if dev else date(2017, 4, 3)
    return [str(start + timedelta(days=j)) for j in range(18) if j % 7 < 5]


def assign(names, *, seed=460):
    groups = defaultdict(list)
    for i in names:
        groups[c.site(i)].append(i)
    for s in sorted(groups):
        ids = sorted(groups[s])
        Random(f"{seed}/{s}").shuffle(ids)
        for j, i in enumerate(ids):
            yield i, "donor" if j < len(ids) // 2 else "local"


def verify(path, pin):
    with path.open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != pin:
            raise ValueError("unexpected source " + path.name)


def extract(electricity, metadata, *, seed=460, calendar=dates):
    verify(electricity, c.SOURCE)
    verify(metadata, META)
    with metadata.open() as f:
        labels = {
            r["building_id"]: r["primaryspaceusage"].strip() for r in csv.DictReader(f)
        }
    with electricity.open() as f:
        rows = csv.reader(f)
        next_header = next(rows)
        cols = {name: i for i, name in enumerate(next_header) if i}
        roles = dict(assign(cols, seed=seed))
        times = defaultdict(list)
        for name, role in roles.items():
            for d in calendar(c.site(name) in c.DEV)[: 2 if role == "donor" else 14]:
                times[d].append(name)
        profiles = defaultdict(list)
        for row in rows:
            day = row[0][:10]
            if day in times and int(row[0][11:13]) in c.HOURS:
                for name in times[day]:
                    profiles[name].append((row[0], c.reading(row[cols[name]])))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    for name, role in roles.items():
        values = [v for _, v in sorted(profiles[name])]
        if len(values) != (24 if role == "donor" else 168):
            raise ValueError("incomplete timestamp grid")
        writer.writerow(
            [name, labels[name], role, *(["-"] if None in values else values)]
        )


def cohort(rows, *, seed=460):
    raw = {}
    for name, label, role, *values in rows:
        if name in raw:
            raise ValueError("duplicate ID")
        raw[name] = (label, role, values)
    stats = defaultdict(lambda: [0] * 5)
    groups = defaultdict(lambda: ({}, {}))
    for name, role in assign(raw, seed=seed):
        label, actual, values = raw[name]
        if role != actual:
            raise ValueError("unexpected building role")
        s = c.site(name)
        j = int(role == "local")
        stats[s][j] += 1
        if values == ["-"]:
            continue
        if len(values) != (168 if j else 24):
            raise ValueError("wrong reading count")
        x = list(map(int, values))
        groups[s][j][name] = (label, [x[k : k + 12] for k in range(0, len(x), 12)])
        stats[s][2 + j] += 1
    sites = {}
    for s, (a, b) in groups.items():
        k = min(len(a), len(b))
        if k >= 2:
            stats[s][4] = k
            sites[s] = (dict(list(a.items())[:k]), dict(list(b.items())[:k]))
    return dict(stats), sites


def pools(teachers, students):
    return [[j for j, v in enumerate(teachers) if v and v == u] for u in students]


def reuse(groups, k):
    # Average the matched draw distributions over covered students only.
    covered = sum(bool(q) for q in groups)
    weights = [F(0)] * k
    for q in groups:
        for j in q:
            weights[j] += F(1, len(q) * covered)
    return weights


def choices(history, priors):
    if len(history) != 4:
        raise ValueError("only calibration days 1-4 permitted")
    uniform = [0] * 11
    local = c.choose(history[2:], uniform)
    full = c.choose(history, uniform)
    policies = dict(
        loss=local["loss"],
        high=local["high"],
        full=full["loss"],
        fullhigh=full["high"],
        common=15,
    )
    loss = c.total(history[2:])
    hours = []
    for d in priors:
        combined = [2 * x + y for x, y in zip(loss, d, strict=True)]
        hours.append(c.ORDER[combined.index(min(combined))])
    return policies, hours


def expect(actions, draws, values, group, weights):
    outcome = {k: F(values[c.INDEX[h]]) for k, h in actions.items()}
    each = [values[c.INDEX[h]] for h in draws]
    outcome["random"] = F(sum(each), len(each))
    if group:
        outcome["match"] = F(sum(each[i] for i in group), len(group))
        outcome["coverage"] = outcome["random"]
        outcome["permutation"] = sum(x * w for x, w in zip(each, weights, strict=True))
    else:
        for k in ("match", "coverage", "permutation"):
            outcome[k] = outcome["loss"]
    return outcome


def evaluate(donors, students):
    labels = [v[0] for v in donors.values()]
    priors = [c.total(v[1]) for v in donors.values()]
    groups = pools(labels, [v[0] for v in students.values()])
    weights = reuse(groups, len(donors))
    rows = {}
    costs = []
    switch = F(0)
    for (name, (_, days)), group in zip(students.items(), groups, strict=True):
        fixed, draws = choices(days[:4], priors)
        held = c.total(days[4:])
        costs.append(expect(fixed, draws, held, group, weights))
        if group:
            switch += F(sum(draws[j] != fixed["loss"] for j in group), len(group))
        rows[name] = dict(fixed=fixed, draws=draws, held=held)
    n = len(students)
    means = {a: sum(r[a] for r in costs) / (n * UNIT) for a in (*ARMS, "match")}
    data = dict(
        donors=list(donors),
        prior=priors,
        students=rows,
        means={a: float(v) for a, v in means.items()},
        covered=sum(bool(q) for q in groups),
        variable=len({tuple(q) for q in groups if q}) >= 2,
        switches=float(switch),
        helpful={
            a: float(sum(max(0, r[a] - r["match"]) for r in costs) / (n * UNIT))
            for a in ARMS
        },
    )
    return means, data


def contrast(gaps, draws):
    n = len(gaps)
    ys = list(map(float, gaps))
    sims = sorted(sum(ys[i] for i in g) / n for g in draws)
    return dict(
        gain=float(sum(gaps) / n),
        wins=sum(v > 0 for v in gaps),
        ties=gaps.count(0),
        interval=[sims[124], sims[4875]],
        drop=[float((sum(gaps) - x) / (n - 1)) for x in gaps] if n > 1 else [],
    )


def experiment(sites):
    if not sites:
        return {"decision": None}
    costs, records = {}, {}
    for k, (donors, students) in sites.items():
        costs[k], records[k] = evaluate(donors, students)
    n = len(sites)
    size = sum(len(v["students"]) for v in records.values())
    means = {a: sum(r[a] for r in costs.values()) / n for a in (*ARMS, "match")}
    rng = Random(4602)
    draws = [rng.choices(range(n), k=n) for _ in range(5000)]
    differences = {a: [r[a] - r["match"] for r in costs.values()] for a in ARMS}
    contrasts = {a: contrast(d, draws) for a, d in differences.items()}
    flags = None
    if n >= 6 and sum(g["variable"] for g in records.values()) >= 3:
        required = means["match"] + F(1, 1000)
        main = (
            all(means[k] >= required for k in MATCH)
            and 2 * contrasts["random"]["wins"] > n
        )
        flags = dict(
            matching=main,
            robust=main
            and sum(differences["permutation"]) > max(differences["permutation"]),
            practical=main and all(means[k] >= required for k in PRIVATE),
        )
    return dict(
        decision=flags,
        means={a: float(x) for a, x in means.items()},
        contrasts=contrasts,
        site_order=list(sites),
        budget=dict(
            learners=size,
            covered=sum(v["covered"] for v in records.values()),
            field_reads=size * 48,
            private_reads=size * 24,
            tags=size * 2,
            lookups=size,
            queries=size * 20,
            scoring=size * 120,
        ),
        hours=c.ORDER,
        sites=records,
    )


def study(dev=False):
    verify(ARCHIVE, PIN)
    with ARCHIVE.open() as stream:
        stats, sites = cohort(
            r for r in csv.reader(stream) if (c.site(r[0]) in c.DEV) == dev
        )
    return experiment(sites) | dict(cohort=stats, dates=dates(dev))


def render():
    s = study()
    records = s.pop("sites")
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
    elif len(sys.argv) == 1:
        print(render())
    else:
        raise SystemExit("usage: use_match.py [--extract electricity.csv metadata.csv]")
