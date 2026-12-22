import json
from random import Random
from transfer_bandit import samples, estimate, test, report, interval


def imitate(demos):
    return estimate([(v, k == j) for x, j in demos for k, v in enumerate(x)])


def cohort(j):
    z = list(samples(j, "imitation"))
    demos = [(x, a) for x, y, b, a, r in z]
    rewards = [(x[a], y[a]) for x, y, b, a, r in z]
    rng = Random(f"perm/{j}")
    shuffled = rng.sample([v for x, v in rewards], len(z))
    actions = rng.sample([a for x, a in demos], len(z))
    tables = dict(
        imitate=imitate(demos),
        permuted=imitate([(x, a) for (x, _), a in zip(demos, actions)]),
        random=imitate([(x, r) for x, y, b, a, r in z]),
        reward=estimate(rewards),
        sham=estimate([(x, v) for (x, _), v in zip(rewards, shuffled)]),
    )
    return test(j, tables, "imitation")


if __name__ == "__main__":
    rows = [cohort(j) for j in range(48)]
    print(
        json.dumps(
            dict(
                accuracy=report(rows),
                gap95=interval([r["imitate"] - r["omit"] for r in rows]),
            ),
            indent=2,
        )
    )
