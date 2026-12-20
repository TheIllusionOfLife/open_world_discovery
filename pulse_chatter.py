from pulse_novelty import CHAT
from pulse_closed import read, extend
from pulse_once import difference
from relay import main


def chat(t, j):
    return CHAT[(t["i"] + int(j == 7)) % 2] if j in (5, 7) else ""


def matches(a, b):
    return sum(
        x.replace(" ", "") == y.replace(" ", "") and u is not None and v is not None
        for (x, u), (y, v) in zip(a, b, strict=True)
    )


def run(s):
    out = extend(s, read("onset")["states"], chat)
    out["summary"].update(
        vs_rotate=difference(out["states"], "rotate"),
        same_as_closed=sum(
            matches(x["log"][4:], y["log"][4:])
            for x, y in zip(out["states"], read("closed")["states"], strict=True)
        ),
    )
    return out


if __name__ == "__main__":
    main(run)
