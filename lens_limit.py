import json
from functools import cache
from pulse_onset import prompt, read, update
from pulse_readers import NOTES
from pulse_once import difference
from shake_plateau import ROOT
from relay import main


@cache
def old(name, key):
    return next(
        r
        for r in map(
            json.loads, (ROOT / f"pulse_{name}.jsonl").read_text().splitlines()
        )
        if r["key"] == key
    )


def base():
    return read("closed")["states"]


def visible(t):
    return prompt(t, NOTES[t["i"]])


def stats(ts):
    d = difference(ts, "closed")
    return dict(
        gain=d["mean"],
        valid=sum(t["log"][-1][1] is not None for t in ts),
        by_track=d["paired"],
    )


def trial(s, key, render):
    ts = []
    lengths = []
    for t in base():
        before = s.cost[0]
        raw = s.query("26b", f"{key}/{t['i']}", render(t), "note", 96)
        lengths.append(s.cost[0] - before)
        ts.append(update(t, raw))
    return stats(ts) | dict(lengths=lengths, proposals=[t["log"][-1] for t in ts])


def run(s):
    return dict(
        original=stats(read("readers")["states"]),
        extended=trial(s, "extended", visible),
    )


if __name__ == "__main__":
    main(run)
