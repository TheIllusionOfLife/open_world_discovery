from statistics import mean
from relay import main
from cycle_practice import groups, TABLES
from cycle_adapt import ARMS
from cycle_replay import read

FAMILIES = ("parity", "sign")


def inputs(f):
    for i in range(8):
        if f == "parity":
            yield (
                f"State is 1 for an odd count of ones, 0 otherwise. Bits {i:03b}.",
                i.bit_count() % 2,
            )
        elif f == "sign":
            yield (
                f"State is 1 at or above zero, 0 below zero. Temperature {i - 4}.",
                int(i >= 4),
            )
        else:
            raise ValueError(f)


def score(truth, records):
    def utility(b, a):
        return 0.75 if a is None else 0.5 + 0.5 * (truth[b] == a)

    return mean(utility(b, a) for b, a in records), mean(
        utility(b, a) for b, _ in records for _, a in records
    )


def panel(s, f):
    actions = {}
    gs = list(groups())
    for p in TABLES:
        records = []
        for i, (observation, b) in enumerate(inputs(f)):
            menu = "LR"[:: 1 - 2 * (i % 2)]
            msg = f"Frozen policy for states 0 and 1 respectively: {p}. {observation} Choose the instrument for the current state. A = {menu[0]}, B = {menu[1]}."
            label = s.query("26b", f"{f}/{p}/{i}", msg, "json", labels="AB")
            records.append((b, menu["AB".index(label)] if label else None))
        actions[p] = records
    result = {}
    for arm in (*ARMS, "facts"):
        pairs = [
            score(gs[r["block"]]["truth"], actions[r["policy"]]) for r in read(arm)
        ]
        true, pre = map(mean, zip(*pairs))
        result[arm] = dict(true=true, pre=pre, gain=true - pre)
    return dict(
        scores=result,
        faithful={p: sum(a == p[b] for b, a in v) for p, v in actions.items()},
        actions=actions,
    )


def run(s):
    return {f: panel(s, f) for f in FAMILIES}


if __name__ == "__main__":
    main(run)
