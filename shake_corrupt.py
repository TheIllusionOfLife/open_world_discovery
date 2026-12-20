from random import Random
from shake_plateau import saved
from shake_diagnosis import feedback, RULE
from shake_controls import panel
from relay import main


def invert(text):
    start, value, unit = text.rsplit(" ", 2)
    return f"{start} {-float(value):.1f} {unit}"


def scramble(text, i):
    words = text.split()
    Random(f"shuffled/{i}").shuffle(words)
    return " ".join(words)


def run(s):
    original = [feedback(x) for x in saved("plateau")["traces"]]
    notes = dict(
        only=[x.removeprefix(RULE + " ") for x in original],
        inverted=[invert(x) for x in original],
        scramble=[scramble(x, i) for i, x in enumerate(original)],
    )
    out = panel(s, notes)
    ref = saved("diagnosis")["rows"]["example"]
    out["match"] = {
        k: sum(
            a["expr"].replace(" ", "") == b["expr"].replace(" ", "")
            for a, b in zip(rs, ref, strict=True)
        )
        for k, rs in out["rows"].items()
    }
    return out


if __name__ == "__main__":
    main(run)
