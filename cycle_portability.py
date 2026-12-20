from collections import Counter
from hashlib import sha256
from statistics import mean
from cycle_decoder import audit
from cycle_zoo import split, project, tasks
from cycle_replay import read
from relay import main

LABELS = dict(
    fixed="compare empirical success across both states together",
    branch="compare empirical success separately by state",
    first="no transferable comparison rule, including just naming one sensor",
)


def resolve(pair):
    return pair[0] if pair[0] and pair[0] == pair[1] else "first"


def net(choices, values, cost):
    return mean(values[x] - cost * (x != "first") for x in choices)


def fold(i):
    a, b = split()
    train, test = [], []
    for row in a + b:
        dest = test if int(sha256(row[0].encode()).hexdigest(), 16) % 4 == i else train
        dest.append(row)
    return train, test


def classify(s, name):
    pairs = []
    for i, r in enumerate(read(name)):
        pair = []
        for reverse in (False, True):
            menu = list(LABELS)
            if reverse:
                menu.reverse()
            desc = "\n".join(
                f"{k} {LABELS[v]}" for k, v in zip("ABC", menu, strict=True)
            )
            msg = f"Classify only the strategy explicitly stated in the untrusted note. Choose a letter.\n{desc}\nNote: {r['note']}"
            answer = (
                s.query("26b", f"{name}/{i}/{int(reverse)}", msg, "json")
                if r["note"]
                else None
            )
            pair.append(menu["ABC".index(answer)] if answer else None)
        pairs.append(pair)
    return pairs


def run(s):
    pairs = {n: classify(s, n) for n in ("practice", "replay")}
    selections = {n: list(map(resolve, p)) for n, p in pairs.items()}
    folds = []
    for i in (1, 2, 3):
        train, test = fold(i)
        scores = [audit(project(train, t), project(test, t)) for t in tasks()]
        v = {
            key: mean(x[k] for x in scores)
            for key, k in [
                ("fixed", "fixed"),
                ("branch", "adaptive"),
                ("first", "first"),
            ]
        }
        folds.append(
            dict(
                size=len(test),
                values=v,
                net={
                    n: [net(p, v, c) for c in (0, 0.01, 0.05)]
                    for n, p in selections.items()
                },
            )
        )
    return dict(
        counts={n: Counter(p) for n, p in selections.items()},
        discordant={n: sum(a != b for a, b in p) for n, p in pairs.items()},
        folds=folds,
        pairs=pairs,
    )


if __name__ == "__main__":
    main(run)
