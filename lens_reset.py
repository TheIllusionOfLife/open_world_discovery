from lens_start import read, step, avg
from relay import main


def base():
    return read("start")["states"]


def gain(ts, other=None):
    if other is None:
        other = base()
    if any(t["i"] != u["i"] for t, u in zip(ts, other, strict=True)):
        raise ValueError("alignment")
    d = [round(u["loss"] - t["loss"], 6) for t, u in zip(ts, other, strict=True)]
    return dict(
        mean=avg(d),
        stalled=avg(d[i] for i in read("start")["stalled"]),
        positive=sum(v > 0 for v in d),
        by_track=d,
    )


def trial(s, key, message=lambda t: "", masked=True):
    states = [step(s, f"{key}/{t['i']}", t, message(t), masked) for t in base()]
    return dict(
        gain=gain(states),
        valid=sum(t["log"][-1][1] is not None for t in states),
        states=states,
    )


def run(s):
    return dict(shown=trial(s, "shown", masked=False), hidden=trial(s, "hidden"))


if __name__ == "__main__":
    main(run)
