from statistics import mean
from random import Random
from relay import main
from shake_plateau import initial, prompt, saved, update

NOISE = "As a commuter I watched a blue suitcase roll across the platform today. A violinist near the station entrance was playing while people were folding their umbrellas."
NOTES = {"continue": "", "noise": NOISE, "fresh": ""}


def message(state, arm, note):
    return prompt(initial(state["i"]) if arm == "fresh" else state, 6, note)


def record(state, raw):
    nxt = update(state, raw)
    r = nxt["history"][-1]
    valid = r["loss"] is not None
    new = valid and r["expr"].replace(" ", "") not in {
        x["expr"].replace(" ", "") for x in state["history"]
    }
    escape = valid and not ("w" in r["expr"] and "/" in r["expr"])
    return r | dict(
        i=state["i"],
        best=nxt["best"],
        gain=round(state["loss"] - nxt["loss"], 6),
        stalled=state["stalled"],
        new=new,
        escape=escape,
    )


def stats(records):
    stalled = [x for x in records if x["stalled"]]
    return dict(
        gain=round(mean(x["gain"] for x in records), 6),
        stalled_gain=round(mean(x["gain"] for x in stalled), 6) if stalled else None,
        restarts=sum(x["gain"] >= 0.05 for x in stalled),
        valid=sum(x["loss"] is not None for x in records),
        new=sum(x["new"] for x in records),
        escape=sum(x["escape"] for x in records),
    )


def panel(s, notes):
    rows = {a: [] for a in notes}
    for st in saved("plateau")["traces"]:
        i = st["i"]
        for a in Random(f"shake/{i}").sample(list(notes), len(notes)):
            note = notes[a] if isinstance(notes[a], str) else notes[a][i]
            raw = s.query("26b", f"{i}/{a}", message(st, a, note), "note", 52)
            rows[a].append(record(st, raw))
    return dict(stats={a: stats(r) for a, r in rows.items()}, rows=rows)


def run(s):
    return panel(s, NOTES)


if __name__ == "__main__":
    main(run)
