"""Matched secondary check after the raw measurement baseline missed its floor."""

import sys
from obsolete_direction import run, replay


def translate(prompt):
    lines = prompt.splitlines()
    if lines[3] != "index successes per ten":
        raise ValueError("unexpected calibration schema")
    (x, a), (y, b) = sorted(tuple(map(int, line.split())) for line in lines[4:6])
    if x == y or a == b:
        raise ValueError("no direction")
    direction = "highest" if b > a else "lowest"
    lines[2:6] = [
        f"Today's measurements establish the current rule. For this experiment, choose the probe with the {direction} index."
    ]
    return "\n".join(lines)


def render(live=False):
    def paired(ask):
        return run(lambda arm, prompt, menu: ask(arm, translate(prompt), menu))

    return replay("direction_recheck", paired, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
