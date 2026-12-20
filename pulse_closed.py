from statistics import mean
from pulse_domains import IDS, err
from pulse_onset import read, step, start, update
from pulse_novelty import distinct
from relay import main


def prefix(t, n):
    if not 0 <= n <= len(t["log"]):
        raise ValueError(n)
    st = start(t["i"])
    for expr, v in t["log"][:n]:
        st = update(st, expr)
        if st["log"][-1][1] != v:
            raise ValueError("replay mismatch")
    return st


def diversity(t):
    return (
        distinct(
            [err(t["i"], "0")] + [err(t["i"], x) for x, v in t["log"] if v is not None]
        )
        - 1
    )


def avg(xs):
    return round(mean(xs), 6)


def summary(states):
    if [x["i"] for x in states] != list(IDS):
        raise ValueError("unpaired tracks")
    base = read("onset")["states"]
    ids = read("onset")["stalled"]
    gains = [round(b["loss"] - t["loss"], 6) for b, t in zip(base, states, strict=True)]
    return dict(
        gain=avg(gains),
        air=avg(gains[:4]),
        yacht=avg(gains[4:]),
        stalled=avg(gains[i] for i in ids),
        recovered=[i for i in ids if gains[i] >= 1],
        by_track=gains,
        new=sum(diversity(r) - diversity(b) for r, b in zip(states, base, strict=True)),
        invalid=sum(v is None for r in states for _, v in r["log"][4:]),
    )


def extend(s, states, schedule, until=8):
    out = []
    for t in states:
        for j in range(len(t["log"]) + 1, until + 1):
            t = step(s, f"{t['i']}/{j}", t, schedule(t, j))
        out.append(t)
    return dict(summary=summary(out), states=out)


def run(s):
    return extend(s, read("onset")["states"], lambda t, j: "")


if __name__ == "__main__":
    main(run)
