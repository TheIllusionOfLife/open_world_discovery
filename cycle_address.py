from cycle_replay import read, evaluate
from cycle_practice import groups, freeze
from relay import main


def personal(archive, i, b):
    entry = archive[2 * i + 1 - b]
    if (entry["block"], entry["seen"]) != (i, 1 - b):
        raise ValueError("wrong pairing")
    return entry["note"]


def detail(cases):
    gs = list(groups())

    def correct(mask):
        return sum(
            r["policy"][r["seen"] ^ mask] == gs[r["block"]]["truth"][r["seen"] ^ mask]
            for r in cases
        )

    return dict(
        seen=correct(0),
        missing=correct(1),
        fixed=sum(r["policy"][0] == r["policy"][1] for r in cases),
    )


def run(s):
    src = read("replay")
    cases = [
        freeze(s, g, b, personal(src, g["i"], b)) for g in groups() for b in range(2)
    ]
    return dict(
        solo=detail(read("practice")), replay=detail(src), personal=detail(cases)
    ) | evaluate(cases, "replay", "practice")


if __name__ == "__main__":
    main(run)
