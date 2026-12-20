from lens_limit import visible, old, trial
from pulse_mask import hide
from pulse_readers import NOTES
from relay import main


def gap(i):
    return (
        old("readers", f"{i}/9")["tokens"][0] - old("mask", f"hidden/{i}")["tokens"][0]
    )


def pad(text, n):
    return text.replace(
        "Mean standardized", "Ignore filler:" + " pad" * n + "\nMean standardized"
    )


def render(t, hidden):
    i = t["i"]
    return pad(
        hide(t, NOTES[i]) if hidden else visible(t), 12 + (gap(i) if hidden else 0)
    )


def run(s):
    v = trial(s, "shown", lambda t: render(t, False))
    h = trial(s, "masked", lambda t: render(t, True))
    return dict(
        gaps=[a - b for a, b in zip(v["lengths"], h["lengths"], strict=True)],
        shown=v,
        masked=h,
    )


if __name__ == "__main__":
    main(run)
