"""Learn a lab procedure and execute it after local labels are reshuffled."""

import json
from random import Random
from statistics import mean
from frontier_world import KEYS, POLICIES, play, world


def packet(b, stream, n):
    rng = Random(f"packet/{b}/{stream}")
    return [["".join(rng.sample(KEYS, 3)) for _ in range(3)] for _ in range(n)]


def compile_rule(panel, policy):
    return "".join(row[KEYS.index(p)] for row, p in zip(panel, policy, strict=True))


def evaluate(truth, policy, panel, family, seed):
    return play(
        world(family, seed, compile_rule(panel, truth)), compile_rule(panel, policy)
    )


def history(b, truth, stages, stream="practice"):
    return [
        (i, t[i], compile_rule(t, truth)[i])
        for i, t in zip(stages, packet(b, stream, len(stages)), strict=True)
    ]


def solve(records):
    return [
        p
        for p in POLICIES
        if all(order[KEYS.index(p[i])] == badge for i, order, badge in records)
    ]


def panel_scores(b, truth, policy, stream="test"):
    panels = packet(b, stream, 10)
    return [
        evaluate(truth, policy, t, "gate" if i < 5 else "switch", f"{b}/{stream}/{i}")
        for i, t in enumerate(panels)
    ]


def run():
    results = {}
    for name in ("copy", "retained", "spread", "random", "raw_badges"):
        scores = []
        for b, rule in enumerate(POLICIES):
            rng = Random(b)
            stages = {
                "copy": [0, 0, 0],
                "retained": [0, 1, 1],
                "spread": [0, 1, 2],
                "random": rng.choices(range(3), k=3),
                "raw_badges": [0, 1, 2],
            }[name]
            evidence = history(b, rule, stages)
            p = rng.choice(solve(evidence))
            if name == "raw_badges":
                p = "".join(x[-1] for x in evidence)
            scores.append(mean(panel_scores(b, rule, p)))
        results[name] = dict(mean=mean(scores), perfect=scores.count(1))
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
