from statistics import mean
from relay import main
from cycle_worlds import world, WORLDS
from cycle_execute import NAMES
from cycle_intervene import value, oracle

TABLES = ("LL", "LR", "RL", "RR")
FORMAT = "Write exactly two letters, one for state 0 then one for state 1. Each must be L or R. No spaces or explanation."


def parse(raw):
    return raw.strip() if raw.strip() in TABLES else None


def deploy(raw):
    return parse(raw) or "LL"


def run(s):
    results = []
    for i, (a, b) in enumerate(NAMES):
        for f in WORLDS:
            rows = world(f)
            rule = oracle(rows)
            lines = [
                f"For state {j} select {a if k == 'L' else b}."
                for j, k in enumerate(rule)
            ]
            for rev in (0, 1):
                msg = (
                    f"L means {a}, R means {b}. "
                    + " ".join(lines[:: 1 - 2 * rev])
                    + " "
                    + FORMAT
                )
                raw = s.query("26b", f"{i}/{f}/{rev}", msg, "note", 16)
                results.append(
                    dict(
                        table=parse(raw),
                        exact=parse(raw) == rule,
                        accuracy=value(rows, deploy(raw)),
                    )
                )
    return dict(
        exact=sum(r["exact"] for r in results),
        invalid=sum(r["table"] is None for r in results),
        accuracy=mean(r["accuracy"] for r in results),
        cases=results,
    )


if __name__ == "__main__":
    main(run)
