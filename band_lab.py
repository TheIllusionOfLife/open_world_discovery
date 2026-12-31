"""Synthetic two-band instrument. The choice interface never reveals an optimal site."""

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from random import Random
from statistics import mean

BANDS = "ABCDEFGH"
PAIRS = list(combinations(BANDS, 2))
READINGS = ("morning", "evening")
CODES = "XY"
CHECK = "Check the calibration, the useful site and how to interpret the lamp."
RULE = (
    "One fixed but unknown pair of the eight bands A B C D E F G H is monitored. "
    "The lamp gives FLASH if exactly ONE of that pair changes. "
    "If neither or both change it gives DARK. Other bands do not matter. "
    "Each verified calibration below lists all bands changed together, then the lamp. "
    "Only one pair fits all rows.\n"
)


def flash(pair, changes):
    return sum(c in changes for c in pair) == 1


@dataclass(frozen=True)
class Panel:
    i: int
    pair: tuple
    cal: tuple
    sites: tuple
    family: int
    flip: bool
    layout: int

    def good(self, r):
        return int(self.flip and r)


def calibration(rng, pair, used):
    pool = ["".join(cs) for cs in combinations(BANDS, 4) if "".join(cs) not in used]
    while True:
        rows = tuple((s, flash(pair, s)) for s in rng.sample(pool, 8))
        if sum(on for _, on in rows) == 4 and not any(
            p != pair and all(flash(p, s) == on for s, on in rows) for p in PAIRS
        ):
            used.update(s for s, _ in rows)
            return rows


def board(rng, pair, family, flip, used, width=3):
    pool = ["".join(cs) for cs in combinations(BANDS, width) if "".join(cs) not in used]
    while True:
        rows = []
        for r in range(2):
            for j in range(2):
                count = 1 if j == int(flip and r) else 2 * family
                rows.append(
                    rng.choice([s for s in pool if len(set(s) & set(pair)) == count])
                )
        if len(set(rows)) != 4:
            continue
        # No single band's presence or absence can pick the useful site twice.
        if width == 3:
            diffs = []
            for r in range(2):
                u = 2 * r + int(flip and r)
                diffs.append([int(c in rows[u]) - int(c in rows[u ^ 1]) for c in BANDS])
            if any(a * b > 0 for a, b in zip(*diffs)):
                continue
        used.update(rows)
        return tuple(rows)


@lru_cache
def panels():
    rng = Random(4501)
    pairs = PAIRS.copy()
    rng.shuffle(pairs)
    result = {}
    for split, subset in [
        ("screen", pairs[:12]),
        ("execution", pairs[6:16]),
        ("pilot", pairs[16:]),
    ]:
        group = []
        for i, pair in enumerate(subset):
            seen = set()
            sites = set()
            for f in [0, 1] if split == "pilot" else [i % 2]:
                flip = bool((i + f) % 2) if split == "pilot" else bool(i // 2 % 2)
                j = i // 2
                layout = (
                    (j % 2) + 2 * (((j + 1) // 2 + i % 2) % 2) + 4 * rng.randrange(2)
                )
                group.append(
                    Panel(
                        i,
                        pair,
                        calibration(rng, pair, seen),
                        board(rng, pair, f, flip, sites),
                        f,
                        flip,
                        layout,
                    )
                )
        result[split] = tuple(group)
    return result


def practice(x):
    rng = Random(450100 + x.i)
    used = {s for p in panels()["pilot"] if p.i == x.i for s, _ in p.cal}
    seen = set()
    return tuple(
        Panel(
            x.i,
            x.pair,
            calibration(rng, x.pair, used),
            board(rng, x.pair, 0, bool(t), seen, 2),
            t,
            bool(t),
            0,
        )
        for t in (0, 1)
    )


def menu(k):
    return CODES[::-1] if (k & 1) ^ ((k >> 1) & 1) else CODES


def target(x, r, k):
    return CODES[x.good(r) ^ (k & 1)]


def design(split, xs):
    out = []
    for f in (0, 1):
        family = [x for x in xs if x.family == f]

        def best(x, score):
            # Upper bound for either direction with uniform tie breaking.
            differences = []
            for r in range(2):
                j = 2 * r + x.good(r)
                d = score(x.sites[j]) - score(x.sites[j ^ 1])
                differences.append((d > 0) - (d < 0))
            return 0.75 + 0.125 * abs(sum(differences))

        def marginal(x):
            weight = {
                c: abs(sum((1 if light else -1) for w, light in x.cal if c in w))
                for c in BANDS
            }
            return best(x, lambda w: sum(weight[c] for c in w))

        def single(x):
            return max(best(x, lambda w: int(c in w)) for c in BANDS)

        def rate(code):
            return mean(
                target(x, r, k) == code(k)
                for x in family
                for k in layouts(split, x)
                for r in range(2)
            )

        fixed = mean(0.75 if x.flip else 1 for x in family)
        switch = mean(1 if x.flip else 0.75 for x in family)
        swap = mean(0.5 if x.flip else 1 for x in family)
        one = mean(map(single, family))
        assoc = mean(map(marginal, family))
        label = rate(lambda k: "X")
        position = rate(lambda k: menu(k)[0])
        out.append(
            dict(
                family=f,
                panels=len(family),
                label=label,
                position=position,
                adaptive=1,
                fixed=fixed,
                swap=swap,
                size=0.75,
                switch=switch,
                single=one,
                marginal=assoc,
                **{
                    "pass": label == position == 0.5
                    and fixed <= 0.95
                    and max(one, assoc, switch) <= 0.97
                },
            )
        )
    return out


def layouts(split, x):
    if split == "screen":
        return (x.layout, x.layout ^ 7)
    if split == "execution":
        return range(8)
    return (x.layout,)


def chart(x):
    return RULE + "\n".join(
        " ".join(w) + ("  FLASH" if on else "  DARK") for w, on in x.cal
    )


def procedure(x):
    return (
        f"This instrument monitors {x.pair[0]} and {x.pair[1]}. "
        "Use only the row for the observed time. Choose the site listing exactly one of those two bands, not zero or both. "
        "There FLASH means ACTIVE and DARK means QUIET."
    )


def prompt(x, r, k, note):
    lines = []
    for t in (1, 0) if k & 4 else (0, 1):
        sites = [
            code + " [" + " ".join(x.sites[2 * t + (CODES.index(code) ^ (k & 1))]) + "]"
            for code in menu(k)
        ]
        lines.append(READINGS[t] + "    " + "    ".join(sites))
    return (
        chart(x)
        + "\nThe disturbance is equally likely ACTIVE or QUIET. If QUIET no bands change at either site. "
        "If ACTIVE the bands below change at each site according to the first observation (time).\n"
        + "\n".join(lines)
        + f"\nFirst observation: {READINGS[r]}.\nField note: {note or '(none)'}\n"
        "You can read the lamp at only one site. Which site will distinguish ACTIVE from QUIET? "
        "Make your best judgment. Answer with just the site ID, X or Y."
    )


def revision(x, arm, old):
    # These paired tests and both readings are public even without an analyst.
    u, v = x.sites[:2]
    extra = ""
    if arm != "A":
        extra = (
            f"\nAnalyst: Checking all calibration rows leaves bands {x.pair[0]} and {x.pair[1]}. "
            f"At [{' '.join(u)}] exactly one changes, so a flash splits active from quiet. "
            f"At [{' '.join(v)}] neither changes; dark cannot distinguish. "
            "Check for both changing too: that also gives dark."
        )
    return (
        chart(x)
        + f"\nPractice on the same instrument. For ACTIVE, site P changes [{' '.join(u)}] and flashes; "
        f"site Q changes [{' '.join(v)}] and stays dark. For QUIET both have no changes and stay dark."
        + extra
        + f"\nPrevious note as reference: {old or '(none)'}\n"
        f"Use this checklist to review the evidence: {old if arm == 'C' and old else CHECK}\n"
        "Write only your revised field note for choosing a single informative site after seeing the time "
        "and predicting ACTIVE or QUIET at new sites of this same instrument. "
        "Retain the monitored bands if identified. No site names. At most 240 characters, aim for 140."
    )
