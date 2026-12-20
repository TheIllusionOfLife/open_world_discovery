import json
from retest_carry import cards, device, aggregate, group, fill


def hidden(pair):
    (h,) = [j for j, (a, b) in enumerate(zip(*pair)) if a != b]
    return h


def variants(r, h):
    return [fill(r, j, 1 - int(r[j])) for j in range(4) if j != h]


def expand(pair):
    return pair + [a for r in pair for a in variants(r, hidden(pair))]


def outside(t):
    return variants(t["decoder"][0], hidden(t["pair"]))


def paired(i):
    t = cards()[i % 32]
    arms = {k: t[k] for k in ["old", "tester", "pair"]}
    arms.update(expand=expand(t["pair"]), all=group("all"))
    return [
        device("outside", i, arms, truth=truth)
        for truth in (t["decoder"], [outside(t)[i // 32]])
    ]


def run():
    rows = [paired(i) for i in range(96)]
    return dict(
        columns="known composite mixed",
        metrics=dict(zip(["clean", "outside"], [aggregate(rs) for rs in zip(*rows)])),
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
