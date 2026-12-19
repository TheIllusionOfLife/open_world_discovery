"""Finite turnover simulation seeded by the independent ballots in the dialogue study."""

from functools import lru_cache
from random import Random
from statistics import mean
import json
from frontier_swap import source
from frontier_dialogue import CODES, lab, select, values
from relay_content import contrast


def schedule(arm):
    return dict(
        early=[0, 1, None, None],
        spread=[0, None, None, 1],
        idle=[-1, -1, None, None],
        isolated=[None] * 4,
    )[arm]


@lru_cache(None)
def results(f, seed):
    r = lab(f, seed)
    v = values(r)
    return [(select(c, r), v[select(c, r)], max(v)) for c in CODES]


def evolve(i, arm, checked):
    state = [(a, f"{i}/{j}") for j, a in enumerate(source()[i]["ballots"])]
    donors = list(state)
    trace = []
    for g in range(3):
        start = list(state)
        events = []
        best = [(-1, None)] * 3
        n = 0
        for slot, s in enumerate(schedule(arm)):
            for j in range(3):
                parent = state[j]
                if s is None:
                    kind = "local"
                    seed = f"fixed-local/{i}/{g}/{j}/{n}"
                    offer = (Random(seed).randrange(3), seed)
                    scores = results("circuit", seed)
                    for x in [parent, offer]:
                        if scores[x[0]][1] > best[j][0]:
                            best[j] = (scores[x[0]][1], x)
                    if scores[offer[0]][1] > scores[parent[0]][1]:
                        state[j] = offer
                elif s >= 0:
                    kind = "message"
                    offer = donors[(j + s + 1) % 3]
                    state[j] = offer
                else:
                    kind = "idle"
                    offer = None
                events.append(
                    dict(
                        slot=slot,
                        agent=j,
                        parent=parent,
                        kind=kind,
                        offer=offer,
                        child=state[j],
                    )
                )
            n += s is None
        if checked:
            state = [x[1] for x in best]
        paths = [
            [
                results(("cell", "threshold")[k % 2], f"fixed-line/{i}/{g}/{k}")[a]
                for k in range(10)
            ]
            for a, _ in state
        ]
        trace.append(
            dict(
                generation=g,
                events=events,
                inherited=list(state),
                experiments=6 * n,
                origins=len({x[1] for x in state}),
                diversity=len({tuple(v[0] for v in path) for path in paths}),
                error=mean(a == 2 for a, _ in state),
                repeat_error=mean(
                    a[0] == b[0] == 2 for a, b in zip(start, state, strict=True)
                ),
                accuracy=mean(v[1] for path in paths for v in path),
            )
        )
    return trace


def run():
    runs = {
        f"{a}/{int(c)}": [evolve(i, a, c) for i in range(6)]
        for a in ("early", "spread", "isolated", "idle")
        for c in (False, True)
    }

    def final(a):
        return [r[-1]["accuracy"] for r in runs[a]]

    return dict(
        deltas={a: contrast(final(a), final("isolated/0")) for a in runs},
        checks={
            a: contrast(final(a + "/1"), final(a + "/0"))
            for a in ("early", "spread", "isolated", "idle")
        },
        summary={
            a: {
                k: [mean(t[g][k] for t in r) for g in range(3)]
                for k in ("accuracy", "origins", "diversity", "error", "repeat_error")
            }
            for a, r in runs.items()
        },
        runs=runs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
