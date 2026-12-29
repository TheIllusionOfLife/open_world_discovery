"""Book an audit before seeing either of tomorrow's candidate signals."""

import json
import room_order as r

ROOT = r.DATA.parent
SCALE = 23
TRIALS = 64 * 138


def daily():
    return list(r.load().values())


def slots(bits):
    return [((bits >> shift) & 63).bit_count() for shift in range(132, -1, -6)]


def nominate(days, goal):
    return r.SENSORS[
        r.best([sum(xs) for xs in zip(*(r.hits(d, goal) for d in days), strict=True)])
    ]


def book(past, goal):
    donor = nominate(past[:5], goal)
    own = nominate(past[5:], goal)
    hist = [slots(d[donor] ^ d[own]) for d in past]
    slot = r.best(list(map(sum, zip(*hist, strict=True))))
    return donor, own, slot, r.best(hist[-1])


def audit(past, day, goal):
    donor, own, slot, yesterday = book(past, goal)
    if donor == own:
        # Identities imply ties by construction. No day-7 information needed.
        disputes = [0] * 23
        votes = [0] * 23
    else:
        # Enumerate all possible audit results for the exact randomized comparator.
        disputes = slots(day[donor] ^ day[own])
        votes = [
            x - y
            for x, y in zip(
                slots(day[goal] ^ day[own]), slots(day[goal] ^ day[donor]), strict=True
            )
        ]
    take = dict(
        book=23 * int(votes[slot] > 0),
        recent=23 * int(votes[yesterday] > 0),
        uniform=sum(v > 0 for v in votes),
        screen=23 * int(votes[r.best(disputes)] > 0),
        full=23 * int(sum(votes) > 0),
        private=0,
        donor=23,
    )
    return dict(
        goal=goal,
        pair=[donor, own],
        paid=donor != own,
        slot=slot,
        recent=yesterday,
        disputes=disputes,
        votes=votes,
        take=take,
    )


def panel(days):
    decisions = [audit(days[:6], days[6], goal) for goal in r.HELD]
    for item in decisions:
        g = days[7]
        d, p = [138 - (g[s] ^ g[item["goal"]]).bit_count() for s in item["pair"]]
        item["future"] = [d, p]
        item["scores"] = {a: n * d + (23 - n) * p for a, n in item["take"].items()} | {
            "best": 23 * max(d, p)
        }
    return decisions


def accept(booked, total, gain):
    return total > 0 and 20 * booked >= total and gain * 200 >= TRIALS * SCALE


def run():
    d = daily()
    blocks = [panel(d[i : i + 8]) for i in range(8, 136, 8)]
    rows = sum(blocks, [])
    paid = sum(t["paid"] for t in rows)
    booked = sum(t["disputes"][t["slot"]] for t in rows)
    total = sum(sum(t["disputes"]) for t in rows)
    sums = {a: sum(t["scores"][a] for t in rows) for a in rows[0]["scores"]}
    gain = sums["book"] - sums["uniform"]

    def delta(group):
        return sum(t["scores"]["book"] - t["scores"]["uniform"] for t in group)

    diffs = list(map(delta, blocks))
    passed = accept(booked, total, gain)
    return dict(
        summary=dict(
            passed=passed,
            adopt=passed
            and all(sums["book"] > sums[k] for k in ("private", "donor", "recent")),
            paid=paid,
            booked=booked,
            total=total,
            informative_ratio=23 * booked / total if total else None,
            accuracy={a: v / (TRIALS * 23) for a, v in sums.items()},
            gain=gain / (TRIALS * 23),
            blocks23=diffs,
            goals23={
                goal: delta([t for t in rows if t["goal"] == goal]) for goal in r.HELD
            },
            wlt=[sum(x > 0 for x in diffs), sum(x < 0 for x in diffs), diffs.count(0)],
            expected_changed=sum(
                abs(t["take"]["book"] - t["take"]["uniform"]) for t in rows
            )
            / 23,
            leave_range=[
                (gain - x) / (15 * 4 * 138 * 23) for x in (max(diffs), min(diffs))
            ],
        ),
        blocks=blocks,
    )


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
