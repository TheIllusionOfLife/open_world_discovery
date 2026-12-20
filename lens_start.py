from functools import cache
import json
from statistics import mean
from pulse_closed import avg
from lens_world import COLS, SOURCE, domain, rows, errors, loss, score
from shake_plateau import ROOT
from relay import main


@cache
def read(name):
    doc = json.loads((ROOT / f"lens_{name}.json").read_text())
    return doc.get("result", doc)


def start(i):
    return dict(i=i, best="0", loss=100, log=[], curve=[])


def add(t, raw):
    x = raw.strip().strip("`").strip()
    try:
        v = score(t["i"], x)
    except ValueError:
        v = None
    win = v is not None and v < t["loss"]
    new = v if win else t["loss"]
    return dict(
        i=t["i"],
        best=x if win else t["best"],
        loss=new,
        log=t["log"] + [[x, v]],
        curve=t["curve"] + [new],
    )


def stalled(curve):
    return round(curve[-3] - curve[-1], 6) < 0.5


def profile(t):
    i = t["i"]
    e = errors(i, t["best"])
    n = len(e)
    out = {}
    for k, col in zip(COLS, zip(*rows(i, 1)), strict=True):
        order = sorted(range(n), key=col.__getitem__)
        out[k] = [
            round(
                mean(e[j] for j in order[h * n // 3 : (h + 1) * n // 3]) / loss(i, "0"),
                2,
            )
            for h in range(3)
        ]
    return out


def prompt(t, note="", masked=False):
    role = ("inventor", "skeptical colleague")[len(t["log"]) % 2]
    history = "; ".join(f"{'?' if masked else x[:100]} -> {v}" for x, v in t["log"])
    return f"""You are the {role}. Add ONE nonlinear feature to a regression that already includes an intercept and all four inputs c s f w (typically 1 to 2). New feature replaces the previous extra feature.
Experiments (lower error wins, linear=100): {history}
Current error {t["loss"]}. Mean residual (actual minus prediction, scaled by linear error) by low/middle/high third of each input: {profile(t)}
Message: {note}
Return ONLY one new expression up to 100 characters. Allowed: c s f w, numbers 0 to 1000, + - * / parentheses, abs(x), sqrt(x), log(x), min(x,y), max(x,y). No powers or explanation."""


def step(s, key, t, note="", masked=False):
    return add(t, s.query("26b", key, prompt(t, note, masked), "note", 64))


def metrics(ts):
    return dict(
        error=avg(t["loss"] for t in ts),
        by_domain={
            k: avg(t["loss"] for t in ts if domain(t["i"]) == k)
            for k in sorted({domain(t["i"]) for t in ts})
        },
        invalid=sum(v is None for t in ts for _, v in t["log"]),
    )


def run(s):
    states = []
    for i in SOURCE:
        t = start(i)
        for j in range(1, 5):
            t = step(s, f"{i}/{j}", t)
        states.append(t)
    return dict(
        metrics=metrics(states),
        stalled=[t["i"] for t in states if stalled(t["curve"])],
        states=states,
    )


if __name__ == "__main__":
    main(run)
