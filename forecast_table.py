"""Controlled, equally likely laws for the value of a final measurement."""

from collections import Counter
from functools import cache
from random import Random
from typing import NamedTuple


PROCEDURE = (
    "Keep only rows consistent with the first result. For each test separately, "
    "group them by that test's result. In each group count each phase and keep "
    "the largest count (ties count once). Add the two retained counts for that "
    "test. Choose the test with the greater sum.\n"
)


def groups(rows, j):
    return tuple(Counter(a[3] for a in rows if a[j + 1] == bit) for bit in (0, 1))


def hits(buckets):
    return sum(max(c.values()) for c in buckets)


class Panel(NamedTuple):
    rows: tuple
    order: int

    @property
    def size(self):
        return len(self.rows) // 2

    def branch(self, r):
        return [a for a in self.rows if a[0] == r]

    def scores(self, r):
        return tuple(hits(groups(self.branch(r), j)) for j in (0, 1))

    def best(self, r):
        x, y = self.scores(r)
        if x == y:
            raise ValueError("no unique best test")
        return int(y > x)

    def balanced(self, r):
        rows = self.branch(r)
        (j,) = [j for j in (0, 1) if sum(a[j + 1] for a in rows) * 2 == len(rows)]
        return j

    @property
    def switch(self):
        return self.best(0) != self.best(1)


def branch(rng, size, r, high, winner):
    # Four laws for each common phase. The optional third phase has two.
    phases = list("PQR"[: 2 + (size == 10)])
    rng.shuffle(phases)
    target = [phases[i // 4] for i in range(size)]
    # Separate the common phases or split each into two pairs.
    even = [i // 4 if high else (i // 2) % 2 for i in range(8)]
    if size == 10:
        even.extend([0, 1])
        rare = [8, 9]
    else:
        start = 4 * rng.randrange(2)
        rare = rng.sample(range(start, start + 4), 2)
    skew = [int(i in rare) for i in range(size)]
    tests = (even, skew) if winner == int(not high) else (skew, even)
    a, b = rng.randrange(2), rng.randrange(2)
    return [
        (r, x ^ a, y ^ b, y_true) for x, y, y_true in zip(*tests, target, strict=True)
    ]


@cache
def panels(stage):
    counts = {"screen": (6, 3, 3), "execution": (5, 3, 2), "design": (12, 6, 6)}
    n, *turns = counts[stage]
    out = []
    for size, switches in zip((8, 10), turns, strict=True):
        seed = f"45501/{stage}/{size}"
        rng = Random(seed)
        flipped = set(rng.sample(range(n), switches))
        high = [set(rng.sample(range(n), (n + r) // 2)) for r in (0, 1)]
        first = set(rng.sample(range(n), n // 2))
        for i in range(n):
            stream = Random(f"{seed}/{i}")
            rows = []
            for r in (0, 1):
                best = int(i in first) ^ (r * (i in flipped))
                block = branch(stream, size, r, i in high[r], best)
                stream.shuffle(block)
                rows.extend(block)
            out.append(Panel(tuple(rows), len(out) % 2))
    return tuple(out)


def layouts(stage):
    return range(8) if stage == "execution" else (0, 7)


def code(test, k):
    return "XY"[test ^ (k & 1)]


class View(NamedTuple):
    labels: str
    best: int
    balanced: int
    columns: tuple


def view(p, r, k):
    left = p.order ^ ((k >> 1) & 1)
    columns = (left, 1 - left)
    labels = "".join(code(j, k) for j in columns)
    return View(labels, p.best(r) ^ left, p.balanced(r) ^ left, columns)


def prompt(p, r, k, arm):
    w = view(p, r, k)
    note = {
        "solo": "",
        "procedure": PROCEDURE,
        "id": f"Choose test {w.labels[w.best]}.\n",
    }[arm]
    table = [f"T {' '.join(w.labels)} phase"]
    rows = p.rows[::-1] if k & 4 else p.rows
    for a in rows:
        table.append(f"{a[0]} {a[1 + w.columns[0]]} {a[1 + w.columns[1]]} {a[3]}")
    return (
        "Each row is one equally likely physical law. Repeated rows count separately. "
        "The tests have exact binary results. You want to correctly predict the final phase.\n"
        + "\n".join(table)
        + f"\nYou measured T = {r}. You can run one more test, then predict the phase "
        "using both results. Select the test that gives the highest probability of a correct "
        "prediction if you predict optimally.\n"
        + note
        + f"Return only {w.labels[0]} or {w.labels[1]}."
    )


def comparisons(rows):
    buckets = [groups(rows, j) for j in (0, 1)]
    score = [hits(g) for g in buckets]
    even = [j for j, g in enumerate(buckets) if g[0].total() == len(rows) // 2]
    (b,) = even

    def prefer(values):
        return (
            sum(score) / 2
            if values[0] == values[1]
            else score[int(values[1] > values[0])]
        )

    def distinct_modes(g):
        # Exact shortcut for these templates, deliberately separate from benchmarks.
        modes = [{label for label, n in c.items() if n == max(c.values())} for c in g]
        return all(len(a) == 1 for a in modes) and modes[0] != modes[1]

    return dict(
        optimal=max(score),
        balanced=score[b],
        skew=score[1 - b],
        largest=prefer([max(max(c.values()) for c in g) for g in buckets]),
        purest=prefer([max(max(c.values()) / c.total() for c in g) for g in buckets]),
        shortcut=score[b if distinct_modes(buckets[b]) else 1 - b],
    )


def design(group):
    totals = Counter()
    for p in group:
        scores = [p.scores(r) for r in (0, 1)]
        totals["fixed"] += max(map(sum, zip(*scores, strict=True)))
        for r in (0, 1):
            totals.update(comparisons(p.branch(r)))
    n = sum(len(p.rows) for p in group)
    rates = {a: t / n for a, t in totals.items()}
    views = [view(p, r, k) for p in group for r in (0, 1) for k in layouts("design")]
    passed = (
        sum(p.switch for p in group) * 2 == len(group)
        and sum(w.labels[w.best] == "X" for w in views) * 2 == len(views)
        and sum(w.best for w in views) * 2 == len(views)
        and sum(w.best == w.balanced for w in views) * 2 == len(views)
        and 100 * (totals["optimal"] - totals["fixed"]) >= 5 * n
        and all(
            100 * (totals["optimal"] - totals[a]) >= 3 * n
            for a in ("balanced", "skew", "largest", "purest")
        )
    )
    return {"pass": passed, "laws": n, "rates": rates}
