"""Active measurement against hidden switch laws, with exact outcome enumeration."""

from itertools import product, combinations
from random import Random
from statistics import mean
from functools import cache
from relay import main

GRID = list(product((0, 1), repeat=4))
ABC = "ABC"
BALANCE = "I run surveys. Check which test leaves about equally many hypotheses on either outcome."
CHAT = "I run surveys. We recorded our field notes in a blue book before lunch."


def avg(xs):
    return round(mean(xs), 6)


def bits(xs):
    return "".join(map(str, xs))


@cache
def library():
    pool = set()
    for size in (2, 3, 4):
        for ids in combinations(range(4), size):
            for mask in product((0, 1), repeat=size):
                totals = [
                    sum(x[j] ^ v for j, v in zip(ids, mask, strict=True)) for x in GRID
                ]
                for level in range(1, size + 1):
                    pool.add(tuple(int(t >= level) for t in totals))
                pool.add(tuple(t % 2 for t in totals))
    return sorted(pool)


def lab(i, seed="design"):
    rng = Random(f"{seed}/{i}")
    for _ in range(1000):
        laws = rng.sample(library(), 6)
        cols = list(zip(*laws))
        bins = [
            [k for k, c in enumerate(cols) if min(sum(c), 6 - sum(c)) == v]
            for v in (1, 2, 3)
        ]
        if all(bins):
            ids = [rng.choice(b) for b in bins]
            rng.shuffle(ids)
            return dict(
                inputs=ids,
                tests=[cols[k] for k in ids],
                future=[c for k, c in enumerate(cols) if k not in ids],
            )
    raise ValueError("no lab")


def rotate(w, k):
    def move(xs):
        return xs[k:] + xs[:k]

    return w | dict(inputs=move(w["inputs"]), tests=move(w["tests"]))


def risk(future, tests, alive=range(6)):
    losses = []
    for truth in alive:
        left = [h for h in alive if all(t[h] == t[truth] for t in tests)]
        for c in future:
            estimate = sum(c[j] for j in left) / len(left)
            losses.append((estimate - c[truth]) ** 2)
    return mean(100 * v for v in losses)


def ask(s, key, p):
    a = s.query("26b", key, p, "json", 8, allow_padding=True)
    if a is None:
        raise ValueError("invalid choice")
    return ABC.index(a)


def prompt(w, note):
    rows = "\n".join(f"{a}: {bits(c)}" for a, c in zip(ABC, w["tests"], strict=True))
    return f"""Six equally likely switch laws. Each test lists their predicted bits in order. Buy one test to reduce squared prediction error on other settings. We keep all matching laws.
{rows}
Note: {note}
Choose A, B or C."""


def summarize(records):
    result = {}
    for arm in records[0]["loss"]:
        values = [r["loss"][arm] for r in records]
        half = len(values) // 2
        result[arm] = dict(
            mean=avg(values), halves=[avg(values[:half]), avg(values[half:])]
        )
    return result


def run(s):
    arms = dict(solo="", chat=CHAT, survey=BALANCE)
    records = []
    for i in range(12):
        w = lab(i)
        values = [risk(w["future"], [c]) for c in w["tests"]]
        row = dict(
            i=i,
            inputs=w["inputs"],
            values=values,
            picks={},
            loss=dict(
                no_test=risk(w["future"], []),
                uniform=avg(values),
                first=avg(values[:2]),
                best=min(values),
                balanced=values[
                    next(j for j, c in enumerate(w["tests"]) if sum(c) == 3)
                ],
            ),
        )
        for arm, note in arms.items():
            js = [
                (ask(s, f"{i}/{arm}/{k}", prompt(rotate(w, k), note)) + k) % 3
                for k in (0, 1)
            ]
            row["picks"][arm] = js
            row["loss"][arm] = avg(values[j] for j in js)
        records.append(row)
    rates = {}
    for a in arms:
        rates[a] = dict(
            same=sum(len(set(r["picks"][a])) == 1 for r in records),
            balanced=sum(
                sum(lab(r["i"])["tests"][j]) == 3
                for r in records
                for j in r["picks"][a]
            ),
        )
    return dict(scores=summarize(records), rates=rates, records=records)


if __name__ == "__main__":
    main(run)
