from statistics import mean
import json
from cycle_replay import read
from cycle_practice import groups, accuracy

ARMS = ("practice", "replay", "address")


def trial(truth, policy):
    true = accuracy(truth, policy)
    pre = mean(accuracy(truth, a * 2) for a in policy)
    return dict(pre=pre, true=true, flip=accuracy(truth, policy[::-1]), gain=true - pre)


def blocks(name):
    cases = read(name)
    out = []
    for g in groups():
        idx = g["i"] * 2
        pair = [trial(g["truth"], r["policy"]) for r in cases[idx : idx + 2]]
        out.append({k: mean(x[k] for x in pair) for k in pair[0]})
    return out


def run():
    base = blocks("practice")
    result = {}
    for arm in ARMS:
        x = blocks(arm)
        diffs = [a["gain"] - b["gain"] for a, b in zip(x, base, strict=True)]
        result[arm] = {k: mean(r[k] for r in x) for k in x[0]} | dict(
            h3=mean(diffs), paired=diffs
        )
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
