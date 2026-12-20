import json
from statistics import mean
from functools import cache
from random import Random
from shake_plateau import ROOT
from pulse_domains import IDS, loss, err, rows, names, parts
from relay import main


@cache
def read(name):
    return json.loads((ROOT / f"pulse_{name}.json").read_text())["result"]


def start(i):
    return dict(i=i, best="0", loss=100, log=[], curve=[])


def stalled(curve):
    return round(curve[-3] - curve[-1], 6) < 0.5


def update(st, raw):
    i = st["i"]
    x = raw.strip().strip("`").strip()
    try:
        value = round(100 * loss(i, x) / loss(i, "0"), 6)
    except ValueError:
        value = None
    win = value is not None and value < st["loss"]
    best = x if win else st["best"]
    score = value if win else st["loss"]
    return dict(
        i=i,
        best=best,
        loss=score,
        log=st["log"] + [[x, value]],
        curve=st["curve"] + [score],
    )


def profile(st):
    i = st["i"]
    e = err(i, st["best"])
    result = {}
    for k, col in zip(names(i), zip(*rows(i)[1]), strict=True):
        order = sorted(range(len(e)), key=col.__getitem__)
        result[k] = [
            round(
                mean(e[j] for j in order[t * len(e) // 3 : (t + 1) * len(e) // 3])
                / loss(i, "0"),
                2,
            )
            for t in range(3)
        ]
    return result


def prompt(st, note):
    i = st["i"]
    role = ("inventor", "skeptical collaborator")[len(st["log"]) % 2]
    train = parts(i)[0]
    examples = [
        " ".join(f"{v:.3g}" for v in (*rows(i)[0][j], train[j][-1]))
        for j in Random(i).sample(range(len(train)), 2)
    ]
    log = "; ".join(f"{x[:100]} -> {v}" for x, v in st["log"])
    return f"""You are the {role}. Improve a linear fit using ONE new nonlinear feature. All original inputs already included. Each trial replaces the previous extra feature. Training sample ({" ".join(names(i))} target):
{chr(10).join(examples)}
Shared experiments, lower error wins: {log}
Best {st["best"]} at {st["loss"]:.3f} (linear=100).
Mean standardized residual by low/middle/high third of each column: {profile(st)}
Optional note: {note}
Give ONLY a new expression (max 100 characters) using variables {" ".join(names(i))}, numbers 0..1000, + - * / parentheses, log(x), sqrt(x), abs(x), min(x,y), max(x,y). No powers or prose."""


def step(s, key, st, note=""):
    return update(st, s.query("26b", key, prompt(st, note), "note", 48))


def run(s):
    states = []
    for i in IDS:
        st = start(i)
        for t in range(4):
            st = step(s, f"{i}/{t + 1}", st)
        states.append(st)
    return dict(
        stalled=[r["i"] for r in states if stalled(r["curve"])],
        curves=[x["curve"] for x in states],
        valid=sum(v is not None for x in states for p, v in x["log"]),
        states=states,
    )


if __name__ == "__main__":
    main(run)
