from pulse_closed import avg, extend, read
from pulse_novelty import CARDS
from relay import main


def note(t, j):
    return CARDS[t["i"] % 4] if j == 5 else ""


def gains(curve):
    return curve[3] - curve[4], curve[4] - curve[7]


def difference(states, reference):
    other = read(reference)["states"]
    if any(a["i"] != b["i"] for a, b in zip(states, other, strict=True)):
        raise ValueError("mismatch")
    ds = [round(b["loss"] - a["loss"], 6) for a, b in zip(states, other, strict=True)]
    return dict(
        mean=avg(ds),
        wins=sum(d > 0 for d in ds),
        losses=sum(d < 0 for d in ds),
        paired=ds,
    )


def run(s):
    r = extend(s, read("onset")["states"], note)
    direct, later = zip(*(gains(t["curve"]) for t in r["states"]))
    r["summary"].update(
        direct=avg(direct),
        later=avg(later),
        vs_closed=difference(r["states"], "closed"),
    )
    return r


if __name__ == "__main__":
    main(run)
