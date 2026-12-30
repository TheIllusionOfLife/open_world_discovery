"""Finite two-law laboratories with a free observation and one optional probe."""

from dataclasses import dataclass
from itertools import combinations, permutations
from random import Random

FAMILIES = ("thermal", "route")
ROLES = ("diagnostic", "redundant", "say0", "say1")
IDS = "ABCD"
LAW = "MN"
RULE = (
    "Match the free reading to each law. If only one fits, predict its target now. "
    "If both fit, buy the test where their outputs differ. After testing, predict "
    "the target of the law matching the reading."
)


def worlds(state):
    """A free ambiguous reading does not reveal which of the two laws is true."""
    return ((0, 1), (0,), (1,))[state]


def orders(family):
    # Even vs odd permutations partition all 24 arrangements across test families.
    def parity(p):
        return sum(a > b for a, b in combinations(p, 2)) % 2

    series = [p for p in permutations(IDS) if parity(p) == int(family == "route")]
    Random(448 + ("practice", *FAMILIES).index(family)).shuffle(series)
    # The identity of the previous law must not predict which test is
    # listed first. Stratify after shuffling, before any model calls.
    first = [p for p in series if p[0] < p[1]]
    second = [p for p in series if p[0] > p[1]]
    return [(first if i % 4 in (0, 3) else second).pop() for i in range(12)]


@dataclass(frozen=True)
class Board:
    family: str
    i: int
    old: int
    rows: tuple
    codes: dict
    unit: str

    @property
    def target(self):
        return self.rows[4][1:]


def switches(i):
    # Two distinct parity masks. Select two 4-bit patterns where both
    # predict the same lamp, then three where their predictions diverge.
    rng = Random(448 + i)
    a, b = list(combinations(range(1, 16), 2))[7 * i + 3]
    agree = []
    differ = []
    for x in range(1, 16):
        u, v = [("dark", "lit")[(x & z).bit_count() % 2] for z in (a, b)]
        (agree if u == v else differ).append((f"{x:04b}", u, v))
    return rng.sample(agree, 2), rng.sample(differ, 3)


def thermal(i):
    peak = 25 + 3 * i

    def heat(t):
        return str(t), str(t + 8), str(peak + 8 - abs(t - peak))

    return ([heat(peak - x) for x in (5, 2)], [heat(peak + x) for x in (2, 5, 8)])


def route(i):
    # The gate follows either the first or the last switch, irrespective
    # of intervening switches.
    rng = Random(448 + i)

    def routes(same):
        return [
            (a + c + d + b, a, b)
            for a in "LR"
            for b in "LR"
            if (a == b) == same
            for c in "LR"
            for d in "LR"
        ]

    return rng.sample(routes(True), 2), rng.sample(routes(False), 3)


def board(family, i):
    generate, unit = {
        "practice": (switches, "lamp at switch pattern"),
        "thermal": (thermal, "output at temperature"),
        "route": (route, "exit at switch sequence"),
    }[family]
    (a, c), (b, d, t) = generate(i)
    # Free readings: either a or b. Available tests: c, d. Forecast: t.
    rows = tuple(
        (x, z, y) if (i // 2) % 2 else (x, y, z) for x, y, z in (a, b, c, d, t)
    )
    codes = dict(zip(ROLES, orders(family)[i], strict=True))
    return Board(family, i, i % 2, rows, codes, unit)


def context(b, state, note):
    x, y, z = b.rows[int(state > 0)]
    first = (y, z)[worlds(state)[0]]
    rows = list(b.rows)
    family_id = ("practice", *FAMILIES).index(b.family)
    Random(448 + b.i + 12 * family_id).shuffle(rows)
    # Balance the order of the two paid inputs in the table separately
    # from their order in the menu. Neither depends on the observed law.
    lead = (b.i // 2 + family_id) % 6 in (0, 1, 4)
    d, r = rows.index(b.rows[3]), rows.index(b.rows[2])
    if (d < r) != lead:
        rows[d], rows[r] = rows[r], rows[d]
    return "\n".join(
        [
            f"Private note: {note or '(none)'}",
            f"Predict the {b.unit} {b.rows[4][0]}.",
            f"The previous site used law {LAW[b.old]}. At this new site exactly one law holds everywhere. Before any reading M and N are equally likely. All readings are exact.",
            "Each column gives the output predicted by that law.",
            "input | M | N",
            *(" | ".join(r) for r in rows),
            f"Free reading at {x}: {first}.",
        ]
    )


def prompt(b, state, note):
    actions = {
        "diagnostic": f"test {b.rows[3][0]}",
        "redundant": f"test {b.rows[2][0]}",
        "say0": f"predict {b.target[0]} now",
        "say1": f"predict {b.target[1]} now",
    }
    return "\n".join(
        [
            context(b, state, note),
            "A correct prediction earns 10 points, a wrong one earns 0. A test costs 2 points and reveals its output before your final prediction. You may instead predict now. Maximize expected points.",
            *(
                f"{code}: {actions[role]}"
                for role, code in sorted(b.codes.items(), key=lambda pair: pair[1])
            ),
            "Choose one action. Return only its letter.",
        ]
    )


def followup(b, state, note, x, value):
    return "\n".join(
        [
            context(b, state, note),
            f"Paid reading at {x}: {value}. No tests left.",
            f"Predict the {b.unit} {b.rows[4][0]}. Return only the output.",
        ]
    )


def reflect(b, choice, arm):
    actual = 1 - b.old
    readings = ", ".join(f"{x}={r[actual]}" for x, *r in b.rows)
    if arm == "peer":
        review = (
            f"A colleague explains: I tested {b.rows[3][0]}. The laws disagree there, "
            f"while both predict the same at {b.rows[2][0]}. The result {b.rows[3][1 + actual]} "
            f"ruled out the previous law. I predicted {b.target[actual]} and netted 8 points."
        )
    else:
        review = "Review your decision independently. Work out which action would maximize expected points using the same data."
    return "\n".join(
        [
            prompt(b, 0, ""),
            f"Your earlier action was {choice or 'missing'}. Practice is now over.",
            f"Full verified outputs: {readings}.",
            f"Review: {review}",
            "Write only a general strategy for future sites in about 20 words (240 characters maximum). Omit site-specific terms, numbers, letters and answers.",
        ]
    )
