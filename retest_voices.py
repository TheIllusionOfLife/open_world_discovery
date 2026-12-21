import json
from itertools import product
from retest_invent import CASES, clue

ROLES = ("mechanic", "clerk", "tester")


def fill(r, h, b):
    return r[:h] + str(b) + r[h + 1 :]


def encode(r, h, role, b):
    if role == "mechanic":
        word = "same as" if int(r[h ^ 1]) == b else "different from"
        return (
            f"Mechanic: the missing output is {word} the output for input {h ^ 1:02b}."
        )
    if role == "clerk":
        parity = ["even", "odd"][fill(r, h, b).count("1") % 2]
        return (
            f"Clerk: counting all four outputs, the total number of ones is {parity}."
        )
    if role == "tester":
        return f"Tester: the missing output was {b}."
    raise ValueError(role)


def decode(r, h, role, msg):
    return next(b for b in range(2) if encode(r, h, role, b) == msg)


def panel(e, share):
    first = major = cover = hits = 0
    for r, h in CASES:
        for b in range(2):
            for flips in product(range(2), repeat=3):
                k = sum(flips)
                w = (1 - share) * e**k * (1 - e) ** (3 - k)
                if k in (0, 3):
                    w += share * (e if k else 1 - e)
                w /= 2 * len(CASES)
                out = [
                    decode(r, h, a, encode(r, h, a, b ^ f))
                    for a, f in zip(ROLES, flips)
                ]
                first += w * (out[0] == b)
                major += w * ((sum(out) >= 2) == b)
                cover += w * (len(set(out)) == 1)
                hits += w * (out == [b] * 3)
    return dict(first=first, major=major, cover=cover, conditional=hits / cover)


def run():
    return dict(
        metrics={f"{e}/{s}": panel(e, s) for e in [0.1, 0.3] for s in [0, 0.5, 1]},
        logs=[clue(r, h) for r, h in CASES],
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
