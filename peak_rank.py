"""Transfer a two-entry peak-search rule as ranks or as clock hours."""

from collections import Counter
from datetime import date, timedelta
import json
from random import Random
from typing import NamedTuple

from visit_reserve import load

SCALE = 10**8
WEIGHT = 110  # Uniform among eleven hours or among ten held signal values.
HOURS = tuple(range(1, 24, 2))
CANDIDATES = tuple(h for h in HOURS if h != 11)
SOURCE_HOURS = sorted([4, 18, *HOURS])
WEEKDAYS = (1, 5)


def profiles():
    raw = load()
    out = {}
    for i in range(2, 371):
        if i % 10 < 2:
            continue
        for w in WEEKDAYS:
            xs = []
            for k in range(26):
                t = date(2014, 7, 1) + timedelta(days=7 * k + w - 1)
                y = raw[i, t.isoformat()]
                xs.append(
                    {
                        h: round(v * SCALE)
                        for h, v in zip(SOURCE_HOURS, y, strict=True)
                        if h in HOURS
                    }
                )
            out[i, w] = xs
    return out


def edges(dev):
    if dev:
        ids = list(range(2, 370, 10))
        return list(zip(ids, ids[1:] + ids[:1], strict=True))
    return [(i, i + 1 if i % 10 != 9 else i - 6) for i in range(3, 370) if i % 10 >= 3]


class Rule(NamedTuple):
    anchor_sum: int
    ranking: tuple
    picks: tuple
    counts: tuple
    ties: tuple
    constant: int

    def signal(self, x):
        return int(x[11] * 4 > self.anchor_sum)

    @property
    def rank_codes(self):
        return tuple(self.ranking.index(h) + 1 for h in self.picks)


def fit(rows, client, w, extra=False):
    if len(rows) != 16:
        raise ValueError("expected only the sixteen history weeks")
    reference = rows[4:8]
    anchor = sum(z[11] for z in reference)
    ranking = tuple(
        sorted(CANDIDATES, key=lambda h: (-sum(z[h] for z in reference), h))
    )
    train = rows[8:16] + (rows[:4] if extra else [])
    tie_order = Random(f"4571/{client}/{w}").sample(CANDIDATES, 11)

    def best(days):
        values = {h: sum(max(x[11], x[h]) for x in days) for h in tie_order}
        top = max(values.values())
        tied = [h for h, v in values.items() if v == top]
        return tied[0], len(tied)

    parts = [[x for x in train if (4 * x[11] > anchor) == v] for v in (0, 1)]
    picks, ties = zip(*(best(days or train) for days in parts), strict=True)
    return Rule(anchor, ranking, picks, tuple(map(len, parts)), ties, best(train)[0])


def actions(sender, client, full):
    constant = client.ranking[sender.ranking.index(sender.constant)]
    return dict(
        clock=sender.picks,
        rank=tuple(client.ranking[j - 1] for j in sender.rank_codes),
        top=(client.ranking[0],) * 2,
        local=client.picks,
        equal=full.picks,
        fixed=(constant,) * 2,
    )


def score(days, bits, menu, arm):
    # Results for reassign and uniform are exact retrospective expectations.
    out = []
    for x, t in zip(days, bits, strict=True):
        if arm == "reassign":
            hours = [menu[b] for b in bits]
        elif arm == "uniform":
            hours = CANDIDATES
        else:
            hours = [menu[t]]
        losses = [max(x.values()) - max(x[11], x[h]) for h in hours]
        multiple = WEIGHT // len(hours)
        out.append((sum(losses) * multiple, losses.count(0) * multiple))
    return out


def evaluate(src, dest, i, j, w):
    sender = fit(src[:16], i, w)
    own = fit(dest[:16], j, w)
    full = fit(dest[:16], j, w, extra=True)
    choices = actions(sender, own, full)
    dates = dest[16:]
    bits = [own.signal(x) for x in dates]
    queries = {a: [v[b] for b in bits] for a, v in choices.items()}
    menus = choices | dict(reassign=choices["rank"], uniform=None)
    scores = {k: score(dates, bits, v, k) for k, v in menus.items()}
    return dict(
        group=i // 10,
        client=j,
        teacher=i,
        weekday=w,
        sender=sender._asdict(),
        recipient=own._asdict(),
        equal=full._asdict(),
        rank_codes=sender.rank_codes,
        signals=bits,
        queries=queries,
        scores=scores,
    )


def verdict(gain, wins, weekdays):
    primary = gain["clock"] >= 0.010 and wins >= 20 and min(weekdays) > 0
    practical = primary and min(gain["top"], gain["equal"]) >= 0.005
    adaptive = primary and min(gain["fixed"], gain["reassign"]) >= 0.005
    return primary, practical, adaptive


def contrast(records, arm, draws):
    groups = [0] * 37
    byday = Counter()
    dates = []
    possible = set()
    different = 0
    for rec in records:
        if arm in rec["queries"]:
            different += sum(
                x != y
                for x, y in zip(
                    rec["queries"]["rank"], rec["queries"][arm], strict=True
                )
            )
        scores = rec["scores"]
        ds = [c[0] - a[0] for c, a in zip(scores[arm], scores["rank"], strict=True)]
        if max(ds) > 0:
            possible.add(rec["group"])
        groups[rec["group"]] += sum(ds)
        byday[rec["weekday"]] += sum(ds)
        dates.extend(ds)
    den = len(dates) * WEIGHT * SCALE
    boot = sorted(sum(groups[i] for i in draw) for draw in draws)
    return dict(
        gain=sum(groups) / den,
        group_gain=[x * 37 / den for x in groups],
        days=[byday[w] * 2 / den for w in WEEKDAYS],
        interval=[boot[124] / den, boot[4875] / den],
        wins=sum(v > 0 for v in groups),
        ties=groups.count(0),
        losses=sum(v < 0 for v in groups),
        possible_wins=len(possible),
        improved=sum(v > 0 for v in dates),
        harmed=sum(v < 0 for v in dates),
        unchanged=dates.count(0),
        changed_hour=different if arm in records[0]["queries"] else None,
        helpful_only=sum(max(v, 0) for v in dates) / den,
    )


def study(dev=False):
    data = profiles()
    records = [
        evaluate(data[i, w], data[j, w], i, j, w)
        for i, j in edges(dev)
        for w in WEEKDAYS
    ]
    scores = {}
    comparisons = {}
    rng = Random(4572)
    draws = [rng.choices(range(37), k=37) for _ in range(5000)]
    for a in records[0]["scores"]:
        results = [z for row in records for z in row["scores"][a]]
        scores[a] = dict(
            regret=sum(z[0] for z in results) / (SCALE * WEIGHT * len(results)),
            exact_hits=sum(z[1] for z in results) / WEIGHT,
            hours=sorted(
                Counter(h for row in records for h in row["queries"][a]).items()
            )
            if a in records[0]["queries"]
            else None,
        )
        if a != "rank":
            comparisons[a] = contrast(records, a, draws)
    usage = dict(
        records=len(records),
        days=10 * len(records),
        flat=sum(
            len(set(x.values())) == 1
            for row in records
            for x in data[row["client"], row["weekday"]][16:]
        ),
        high=sum(sum(row["signals"]) for row in records),
        distinct=sum(len(set(row["rank_codes"])) > 1 for row in records),
        active=sum(len(set(row["queries"]["rank"])) > 1 for row in records),
        training={
            k: dict(
                empty=sum(v == 0 for row in records for v in row[k]["counts"]),
                tied_choices=sum(v > 1 for row in records for v in row[k]["ties"]),
            )
            for k in ("sender", "recipient", "equal")
        },
    )
    clock = comparisons["clock"]
    primary, practical, adaptive = verdict(
        {k: c["gain"] for k, c in comparisons.items()}, clock["wins"], clock["days"]
    )
    return dict(
        decision=None
        if dev
        else dict(representation=primary, practical=practical, adaptive=adaptive),
        usage=usage,
        scores=scores,
        contrasts=comparisons,
        records=records,
    )


def render():
    summary = study()
    records = summary.pop("records")
    return (
        json.dumps(summary, indent=2, sort_keys=True)[:-2]
        + ',\n  "records": [\n'
        + ",\n".join(
            "    " + json.dumps(r, sort_keys=True, separators=(",", ":"))
            for r in records
        )
        + "\n  ]\n}"
    )


if __name__ == "__main__":
    print(render())
