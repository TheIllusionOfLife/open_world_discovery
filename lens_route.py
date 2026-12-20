from lens_transfer import compare, lesson, ARMS, TARGET
from lens_start import read
from relay import main


def shift(i):
    return i // 4 * 4 + (i + 1) % 4


def run(s):
    r = compare(s, ARMS, TARGET, lambda a, i: lesson(a, shift(i)))
    matched = read("transfer")
    d = {
        a: [
            round(t["loss"] - u["loss"], 6)
            for t, u in zip(r["groups"][a], matched["groups"][a], strict=True)
        ]
        for a in ARMS
    }
    return r | dict(matched_gain=d)


if __name__ == "__main__":
    main(run)
