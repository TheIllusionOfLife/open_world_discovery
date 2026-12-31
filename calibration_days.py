"""Measure the field days needed to select a second peak reading at new buildings."""

import csv
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import file_digest
import json
from math import isfinite, lcm, log1p
from pathlib import Path
from random import Random
import sys


SOURCE = "039d909d8981e2d69eaeb366144e6ab7e84fa5e7e216aee42bddd95384a66418"
ARCHIVE = Path(__file__).parent / "evidence/calibration_hours.csv"
DEV = {"Bear", "Bobcat", "Bull"}
SCALE = 10**6
HOURS = tuple(range(1, 24, 2))
ORDER = (15, 13, 17, 9, 19, 7, 21, 5, 23, 3, 1)
INDEX = {h: i for i, h in enumerate(ORDER)}
GRID = range(9)
SELF = ("loss", "high")
PRIVATE = (*SELF, "at15", "at13")
ARMS = (*PRIVATE, "mix", "winner")


def site(name):
    return name.split("_", 1)[0]


def dates(dev):
    start = date(2016, 2, 1) if dev else date(2017, 2, 6)
    return [str(start + timedelta(days=k)) for k in range(26) if k % 7 < 5]


def assign(names):
    sites = defaultdict(list)
    for name in names:
        sites[site(name)].append(name)
    for key in sorted(sites):
        ids = sorted(sites[key])
        Random("459/" + key).shuffle(ids)
        for i, name in enumerate(ids):
            yield name, "donor" if i < len(ids) // 5 else "local"


def reading(text):
    if not text.strip():
        return None
    value = float(text)
    if not isfinite(value) or value < 0:
        return None
    return round(SCALE * log1p(value))


def pack(stream):
    """Use only role-specific dates. Mark incomplete buildings before making blocks."""
    rows = csv.reader(stream)
    stamp, *ids = next(rows)
    if stamp != "timestamp" or len(ids) != len(set(ids)):
        raise ValueError("invalid meter header")
    positions = {name: i + 1 for i, name in enumerate(ids)}
    plans = dict(assign(ids))
    wanted = {}
    groups = defaultdict(list)
    for name, role in plans.items():
        groups[site(name) in DEV, role].append(name)
    for (dev, role), names in groups.items():
        days = dates(dev)[:2] if role == "donor" else dates(dev)[2:]
        for d in days:
            for h in HOURS:
                wanted[f"{d} {h:02}:00:00"] = names
    profiles = defaultdict(list)
    for row in rows:
        if row[0] not in wanted:
            continue
        for name in wanted.pop(row[0]):
            profiles[name].append((row[0], reading(row[positions[name]])))
    if wanted:
        raise ValueError("missing timestamps")
    for name, role in plans.items():
        values = [v for _, v in sorted(profiles[name])]
        yield [name, role, *(["-"] if None in values else map(str, values))]


def extract(path):
    with path.open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != SOURCE:
            raise ValueError("unexpected raw electricity file")
    with path.open() as f:
        csv.writer(sys.stdout, lineterminator="\n").writerows(pack(f))


def cohort(rows):
    """A missing profile stays in its original pool and cannot change another role."""
    pools = defaultdict(lambda: {"donor": {}, "local": {}})
    totals = Counter()
    incoming = {}
    for name, role, *values in rows:
        if name in incoming:
            raise ValueError("repeated building")
        incoming[name] = role, values
    for name, role in assign(incoming):
        recorded, values = incoming[name]
        if recorded != role:
            raise ValueError("role differs from prespecified assignment")
        k = site(name)
        totals[k, role] += 1
        pool = pools[k][role]
        if values == ["-"]:
            continue
        if len(values) != (24 if role == "donor" else 216):
            raise ValueError("wrong history length")
        numbers = tuple(map(int, values))
        if min(numbers) < 0:
            raise ValueError("negative transformed reading")
        pool[name] = [numbers[i : i + 12] for i in range(0, len(numbers), 12)]
    stats, blocks = {}, {}
    for k, pool in pools.items():
        donors, clients = list(pool["donor"].items()), list(pool["local"].items())
        n = min(len(donors) // 2, len(clients) // 8)
        stats[k] = {
            "donor": [totals[k, "donor"], len(donors), n * 2],
            "local": [totals[k, "local"], len(clients), n * 8],
        }
        if n:
            blocks[k] = [
                (dict(donors[2 * i : 2 * i + 2]), dict(clients[8 * i : 8 * i + 8]))
                for i in range(n)
            ]
    return stats, blocks


def misses(day):
    peak = max(day)
    return [peak - max(day[5], day[h // 2]) for h in ORDER]


def total(days):
    return (
        [sum(xs) for xs in zip(*(misses(day) for day in days), strict=True)]
        if days
        else [0] * 11
    )


def choose(history, donor):
    """Return a single hour per policy. There is no access to evaluation days."""
    loss = total(history)
    high = [sum(day[h // 2] for day in history) for h in ORDER]
    best = donor.index(min(donor))
    margin = sum(donor) - 11 * donor[best]
    mixed = [4 * a + b for a, b in zip(loss, donor, strict=True)]
    coarse = [40 * a + (0 if j == best else margin) for j, a in enumerate(loss)]
    return dict(
        loss=ORDER[loss.index(min(loss))],
        high=ORDER[high.index(max(high))],
        mix=ORDER[mixed.index(min(mixed))],
        winner=ORDER[coarse.index(min(coarse))],
        at15=15,
        at13=13,
    )


def observe(history, held, donor):
    if len(history) != 8 or len(held) != 10:
        raise ValueError("expected eight calibration and ten scoring days")
    selections = [choose(history[8 - n :], donor) for n in GRID]
    # Full outcomes are used only for scoring and verifying the unused alternatives.
    return dict(
        choices={a: [s[a] for s in selections] for a in ARMS},
        regret=total(held),
        hits=[xs.count(0) for xs in zip(*(misses(day) for day in held), strict=True)],
    )


def selected(record, arm, n, key="regret"):
    return record[key][INDEX[record["choices"][arm][n]]]


def subtotal(rows, key):
    return {
        arm: [sum(selected(r, arm, n, key) for r in rows) for n in GRID] for arm in ARMS
    }


def site_curves(panel):
    # Integer numerators keep all threshold tests exact even for unequal site sizes.
    size = lcm(*(len(rows) for rows in panel.values()))
    result = {}
    for k, rows in panel.items():
        factor = size // len(rows)
        result[k] = {
            a: [v * factor for v in series]
            for a, series in subtotal(rows, "regret").items()
        }
    return result, size * 10 * SCALE


def average(sites):
    curves = {
        a: [sum(col) for col in zip(*(s[a] for s in sites), strict=True)] for a in ARMS
    }
    # Choose between *whole* private policies after aggregation, never per building.
    curves["private"] = [min(curves[a][i] for a in PRIVATE) for i in GRID]
    return curves


def crossings(curves, den):
    target = curves["loss"][8] + den // 500
    first = {
        a: next((n for n, v in enumerate(row) if v <= target), None)
        for a, row in curves.items()
    }
    sustained = {
        a: next((n for n in GRID if max(row[n:]) <= target), None)
        for a, row in curves.items()
    }
    return target, first, sustained


def savings(first):
    m = first["mix"]
    if m is None:
        return dict.fromkeys(("gross", "shared", "full", "vs_loss"))
    gross = first["private"] - m
    return dict(
        gross=gross, shared=gross - 0.5, full=gross - 4, vs_loss=first["loss"] - m
    )


def matched(curves, den):
    # A uniformly allocated extra day for four of eight costs half a day in expectation.
    return {
        "shared": {
            a: [
                (curves[a][n] + curves[a][n + 1] - 2 * curves["mix"][n]) / (2 * den)
                for n in range(8)
            ]
            + [None]
            for a in SELF
        },
        "full": {
            a: [(curves[a][n + 4] - curves["mix"][n]) / den for n in range(5)]
            + [None] * 4
            for a in SELF
        },
    }


def decision(curves, den, sites):
    if len(sites) < 6:
        return None
    _, first, sustained = crossings(curves, den)
    m = first["mix"]
    saved = savings(first)
    parity = matched(curves, den)
    detail = (
        sum(curves["winner"][n] - curves["mix"][n] for n in (1, 2, 4)) * 1000 >= 3 * den
    )
    primary = (
        m is not None
        and saved["gross"] >= 1
        and sustained["mix"] == m
        and (curves["private"][m] - curves["mix"][m]) * 1000 >= den
        and 2 * sum(s["loss"][m] > s["mix"][m] for s in sites.values()) > len(sites)
    )
    result = dict(primary=primary, detail=detail)
    for mode, controls in parity.items():
        result[mode] = (
            primary
            and saved[mode] > 0
            and all(row[m] is not None and row[m] >= 0 for row in controls.values())
        )
    return result


def resampling(sites, scale):
    # Draw whole sites, keeping all budgets, agents and held dates together.
    rng = Random(4592)
    population = list(sites.values())
    count = len(population)
    bins = Counter()
    contrasts = [[] for _ in GRID]
    for _ in range(5000):
        curves = average(rng.choices(population, k=count))
        _, first, _ = crossings(curves, scale * count)
        gap = savings(first)["gross"]
        bins["unreached" if gap is None else str(gap)] += 1
        for n in GRID:
            contrasts[n].append(curves["loss"][n] - curves["mix"][n])
    intervals = []
    for values in contrasts:
        values.sort()
        intervals.append([values[i] / (scale * count) for i in (124, 4875)])
    dropped = {}
    if count > 1:
        for key in sites:
            curves = average([v for k, v in sites.items() if k != key])
            _, first, _ = crossings(curves, scale * (count - 1))
            dropped[key] = first
    return dict(savings=bins, loss_minus_mix=intervals, omit_site=dropped)


def diagnostics(rows, arm):
    out = []
    for n in GRID:
        differences = [selected(r, arm, n) - selected(r, "mix", n) for r in rows]
        out.append(
            dict(
                changed=sum(
                    r["choices"][arm][n] != r["choices"]["mix"][n] for r in rows
                ),
                improved=sum(d > 0 for d in differences),
                harmed=sum(d < 0 for d in differences),
                gain=sum(differences) / (len(rows) * 10 * SCALE),
                helpful_only=sum(max(d, 0) for d in differences)
                / (len(rows) * 10 * SCALE),
            )
        )
    return out


def summarize(panel, resample=True):
    if not panel:
        return {"decision": None, "sites": {}}
    sites, scale = site_curves(panel)
    curves = average(list(sites.values()))
    den = scale * len(sites)
    target, first, sustained = crossings(curves, den)
    result = dict(
        curves={a: [v / den for v in values] for a, values in curves.items()},
        hits=subtotal([record for rows in panel.values() for record in rows], "hits"),
        target=target / den,
        first=first,
        sustained=sustained,
        savings=savings(first),
        decision=decision(curves, den, sites),
        detail_gain=sum(curves["winner"][n] - curves["mix"][n] for n in (1, 2, 4))
        / (den * 3),
        matched=matched(curves, den),
        sites={
            k: {a: diagnostics(rows, a) for a in ARMS if a != "mix"}
            for k, rows in panel.items()
        },
    )
    if resample:
        result["bootstrap"] = resampling(sites, scale)
    return result


def study(dev=False):
    with ARCHIVE.open("rb") as raw:
        if (
            file_digest(raw, "sha256").hexdigest()
            != "65d4d02fa9e1c0c29090a634d47f4490e627ebcade85d4dc4038ab86e59d9e4a"
        ):
            raise ValueError("calibration archive changed")
    with ARCHIVE.open() as stream:
        stats, blocks = cohort(
            r for r in csv.reader(stream) if (site(r[0]) in DEV) == dev
        )
    panel = defaultdict(list)
    records = []
    for key, groups in blocks.items():
        for teachers, recipients in groups:
            prior = total([d for profile in teachers.values() for d in profile])
            students = {}
            for name, data in recipients.items():
                record = observe(data[:8], data[8:], prior)
                students[name] = record
                panel[key].append(record)
            records.append(
                dict(site=key, donors=list(teachers), prior=prior, students=students)
            )
    size = len(records)
    return dict(
        dates=dates(dev),
        hours=ORDER,
        cohort=stats,
        usage=dict(
            sites=len(panel),
            blocks=size,
            donors=size * 2,
            recipients=size * 8,
            shared_history=size * 4 * 12,
            full_charge=size * 8 * 4 * 12,
            local_history=[size * 8 * 12 * n for n in GRID],
            test_queries=size * 8 * 20,
            test_including_targets=size * 8 * 120,
        ),
        evaluation=summarize(panel, resample=not dev),
        records=records,
    )


def render():
    return json.dumps(study(), sort_keys=True, indent=2)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--extract":
        extract(Path(sys.argv[2]))
    elif len(sys.argv) == 1:
        print(render())
    else:
        raise SystemExit("usage: calibration_days.py [--extract electricity.csv]")
