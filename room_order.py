"""Train measurement policies on matched or exchanged lesson orders (Issue #381)."""

from collections import Counter
import csv
from datetime import datetime, timedelta
from hashlib import sha256
from io import TextIOWrapper
from itertools import permutations
import json
from math import isfinite, sumprod
from pathlib import Path
from random import Random
from zipfile import ZipFile


def columns(rooms):
    return tuple(k + r for r in rooms for k in ("T", "RH_"))


SENSORS = columns("248")
TRAIN = columns("137")
HELD = columns("59")
ALL = SENSORS + TRAIN + HELD
DATA = Path(__file__).parent / "evidence/room_rises.csv"
SOURCE = "2fccf354445d886e7917620b0195db1f3e3e34d5a067a93b844694a4c561255a"
FIRST = datetime(2016, 1, 12)
ORDERS = tuple(permutations(range(6)))


def rises(values):
    if len(values) != 144 or not all(map(isfinite, values)):
        raise ValueError("Incomplete sensor day")
    return "".join("1" if v > u else "0" for u, v in zip(values, values[6:]))


def extract(archive, target):
    """One 138-bit string per channel and day, earliest comparison first."""
    if sha256(Path(archive).read_bytes()).hexdigest() != SOURCE:
        raise ValueError("Wrong UCI archive")
    with ZipFile(archive) as z, z.open("energydata_complete.csv") as src:
        rows = list(csv.DictReader(TextIOWrapper(src)))
    if len(rows) != 19735:
        raise ValueError("Unexpected source length")
    with Path(target).open("x", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["date", *ALL])
        for d in range(136):
            start = FIRST + timedelta(days=d)
            index = 42 + 144 * d
            day = rows[index : index + 144]
            if any(
                datetime.fromisoformat(r["date"]) != start + timedelta(minutes=10 * i)
                for i, r in enumerate(day)
            ):
                raise ValueError("Non-contiguous timestamps")
            writer.writerow(
                [start.date(), *(rises([float(r[k]) for r in day]) for k in ALL)]
            )


def load():
    if (
        sha256(DATA.read_bytes()).hexdigest()
        != "a436a8ffc4ce042e5d29edccde4cdd2009ff2a696eeb6a120872a12a809ed22c"
    ):
        raise ValueError("Unexpected sensor records")
    with DATA.open() as f:
        return {r["date"]: {k: int(r[k], 2) for k in ALL} for r in csv.DictReader(f)}


def hits(day, goal):
    return tuple(138 - (day[goal] ^ day[s]).bit_count() for s in SENSORS)


def features(day, goal):
    result = []
    for sensor, correct in zip(SENSORS, hits(day, goal), strict=True):
        different = day[goal] ^ day[sensor]
        late_errors = (different & ((1 << 69) - 1)).bit_count()
        gap = abs(day[goal].bit_count() - day[sensor].bit_count())
        result.append(
            (
                correct - 69,
                69 - 2 * late_errors,
                69 - gap,
                69 * (sensor[0] == goal[0]),
                *(69 * (sensor == s) for s in SENSORS),
            )
        )
    return result


def best(y):
    return y.index(max(y))


def choose(w, menu):
    return best([sumprod(w, v) for v in menu])


def fit(w, x, y, order, rates):
    for i, rate in zip(order, rates, strict=True):
        a = choose(w, x[i])
        b = best(y[i])
        if y[i][a] < y[i][b]:
            w = tuple(
                v + rate * (u - t) for v, u, t in zip(w, x[i][b], x[i][a], strict=True)
            )
    return w


def schedule(w, x, y):
    loss = [max(r) - r[choose(w, m)] for m, r in zip(x, y, strict=True)]
    return tuple(sorted(range(len(loss)), key=loss.__getitem__, reverse=True))


def lesson(before, after):
    return [features(before, g) for g in TRAIN], [hits(after, g) for g in TRAIN]


def decisions(w, x):
    return tuple(choose(w, m) for m in x)


def score(actions, y):
    return tuple(r[a] for a, r in zip(actions, y, strict=True))


def plan(days):
    """Freeze every action including solo permutations without the scored day."""
    if len(days) != 7:
        raise ValueError("Planning requires exactly seven days")
    warm = [
        fit((0,) * 10, *lesson(days[i], days[i + 1]), range(6), range(1, 7))
        for i in (0, 2)
    ]
    x, y = lesson(days[4], days[5])
    orders = [schedule(w, x, y) for w in warm]
    exam = [features(days[6], g) for g in HELD]
    copy = (
        tuple(best([sum(col) for col in zip(*y[k::2], strict=True)]) for k in (0, 1))
        * 2
    )
    plans = []
    for i, w in enumerate(warm):
        own, other = orders[i], orders[1 - i]
        history = dict(
            warm=w,
            order=own,
            donor=other,
            lesson_hits=y,
            before=decisions(w, x),
            copy=copy,
            prior=tuple(best(hits(days[6], g)) for g in HELD),
        )
        for arm, order in (("C", own), ("B", other)):
            learned = fit(w, x, y, order, range(6, 0, -1))
            history[arm + "_weights"] = learned
            history[arm + "_lesson"] = decisions(learned, x)
            history[arm] = decisions(learned, exam)
        history["A"] = [
            decisions(fit(w, x, y, p, range(6, 0, -1)), exam) for p in ORDERS
        ]
        plans.append(history)
    return plans


def reversals(y):
    winners = [{a for a, v in enumerate(r) if v == max(r)} for r in y]
    return [j for j in range(0, len(y), 2) if winners[j].isdisjoint(winners[j + 1])]


def joint(actions, y):
    return sum(
        all(y[i][actions[i]] == max(y[i]) for i in (j, j + 1)) for j in reversals(y)
    )


def interval(draws, nums, dens):
    """Ratios of sums. A resampled block includes both histories and all goals."""
    ratios = []
    for ids in draws:
        den = sum(dens[i] for i in ids)
        if den:
            ratios.append(100 * sum(nums[i] for i in ids) / den)
    ratios.sort()
    return dict(
        pp=round(100 * sum(nums) / sum(dens), 6) if sum(dens) else None,
        ci95=[round(ratios[int(p * (len(ratios) - 1))], 6) for p in (0.025, 0.975)]
        if ratios
        else None,
        empty_draws=len(draws) - len(ratios),
    )


ARMS = ("A", "B", "C", "copy", "prior")
M = len(ORDERS)


def block(start, days):
    plans = plan(days[:7])
    y = [hits(days[7], g) for g in HELD]
    diagnostics = Counter()
    histories = []
    # A units are counts over orders. Scale deterministic arms to the same units.
    totals = {arm: [0] * 4 for arm in ARMS}
    pairs = dict.fromkeys(ARMS, 0)
    for plan_row in plans:
        p = plan_row.copy()
        freq = Counter(p.pop("A"))
        p["solo_action_counts"] = [[list(a), n] for a, n in sorted(freq.items())]
        p["order_range"] = [
            min(sum(score(a, y)) for a in freq),
            max(sum(score(a, y)) for a in freq),
        ]
        p["order_joint_max"] = max(joint(a, y) for a in freq)
        for arm in ARMS:
            counts = freq if arm == "A" else {p[arm]: M}
            for a, n in counts.items():
                pairs[arm] += n * joint(a, y)
                for j, h in enumerate(score(a, y)):
                    totals[arm][j] += n * h
        for name in ("before", "B_lesson", "C_lesson"):
            diagnostics[name] += sum(score(p[name], p["lesson_hits"]))
        for prior, a, b, r in zip(p["prior"], p["C"], p["B"], y, strict=True):
            stable = r[prior] == max(r)
            kind = "stable" if stable else "switch"
            diagnostics[kind] += 1
            for arm, t in (("B", b), ("C", a)):
                diagnostics[kind + "_" + arm + "_kept"] += int(t == prior)
                diagnostics[kind + "_" + arm + "_optimal"] += int(r[t] == max(r))
            if a != b:
                diagnostics["changed"] += 1
                diagnostics["bound_hits"] += max(r) - min(r)
                diagnostics[
                    "higher" if r[a] > r[b] else "lower" if r[a] < r[b] else "tied"
                ] += 1
                diagnostics["fixed_error"] += int(r[a] == max(r) > r[b])
                diagnostics["spoiled"] += int(r[b] == max(r) > r[a])
        histories.append(p)
    return dict(
        start=start,
        hits=y,
        reversal_positions=reversals(y),
        same_order=plans[0]["order"] == plans[1]["order"],
        same_first=plans[0]["order"][0] == plans[1]["order"][0],
        histories=histories,
        hits_x720=totals,
        joint_x720=pairs,
        diagnostics=dict(diagnostics),
    )


def summary(blocks):
    rng = Random(381)
    n = len(blocks)
    draws = [rng.choices(range(n), k=n) for _ in range(10000)]
    denom = 2 * 4 * 138 * n
    opportunities = [2 * len(b["reversal_positions"]) for b in blocks]

    def combined(arm, room):
        return sum(sum(b["hits_x720"][arm][room]) for b in blocks)

    totals = {a: combined(a, slice(None)) for a in ARMS}
    strict = {a: sum(b["joint_x720"][a] for b in blocks) for a in ARMS}

    def rate(num, den):
        return round(100 * num / den, 6) if den else None

    accuracy = {a: rate(t, M * denom) for a, t in totals.items()}
    rooms = {
        r: {a: rate(combined(a, s), M * denom // 2) for a in ARMS}
        for r, s in (("5", slice(2)), ("9", slice(2, 4)))
    }
    both = {a: rate(v, M * sum(opportunities)) for a, v in strict.items()}
    diff = {}
    for a, c in (("C", "B"), ("C", "A"), ("B", "A")):
        d = [sum(b["hits_x720"][a]) - sum(b["hits_x720"][c]) for b in blocks]
        q = [b["joint_x720"][a] - b["joint_x720"][c] for b in blocks]
        diff[a + "-" + c] = dict(
            accuracy=interval(draws, d, [M * 8 * 138] * n),
            joint=interval(draws, q, [v * M for v in opportunities]),
            wins=sum(v > 0 for v in d),
            losses=sum(v < 0 for v in d),
            ties=d.count(0),
        )
    covered = sum(opportunities) > 0 and not all(b["same_order"] for b in blocks)
    mechanism = covered and all(
        100 * (totals["C"] - totals[a]) >= M * denom
        and strict["C"] > strict[a]
        and all(row["C"] > row[a] for row in rooms.values())
        for a in ("A", "B")
    )
    practical = all(totals["C"] > totals[a] for a in ("copy", "prior"))
    diag = Counter()
    for b in blocks:
        diag.update(b["diagnostics"])
    best_orders = sum(p["order_range"][1] for b in blocks for p in b["histories"])
    return dict(
        adopt=mechanism and practical,
        mechanism=mechanism if covered else None,
        beats_simple_rules=practical,
        accuracy_pct=accuracy,
        room_pct=rooms,
        reversal_joint_pct=both,
        contrasts=diff,
        scored_per_arm=denom,
        joint_chances=sum(opportunities),
        hits_x720=totals,
        joint_x720=strict,
        same_order_blocks=sum(b["same_order"] for b in blocks),
        same_first_blocks=sum(b["same_first"] for b in blocks),
        lesson_pct={
            k: rate(diag[k], 2 * n * 6 * 138)
            for k in ("before", "B_lesson", "C_lesson")
        },
        diagnostics=dict(diag),
        cb_range_bound_pp=rate(diag["bound_hits"], denom),
        ca_order_bound_pp=rate(M * best_orders - totals["A"], M * denom),
        best_order_pct=rate(best_orders, denom),
        fixed_pct=[
            rate(sum(r[i] for b in blocks for r in b["hits"]), denom // 2)
            for i in range(6)
        ],
        hindsight_pct=rate(sum(max(r) for b in blocks for r in b["hits"]), denom // 2),
    )


def run():
    days = load()
    dates = list(days)
    blocks = [
        block(dates[i], [days[d] for d in dates[i : i + 8]]) for i in range(8, 136, 8)
    ]
    return dict(
        summary=summary(blocks),
        sensors=SENSORS,
        lesson=TRAIN,
        targets=HELD,
        blocks=blocks,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
