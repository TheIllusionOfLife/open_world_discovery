from lens_world import rows, errors, loss
from lens_reset import trial, gain
from lens_start import read
from relay import main

OPERATOR = "I run the equipment. These are four runs from my notebook."


def worst(e):
    return sorted(range(len(e)), key=lambda j: -abs(e[j]))[:4]


def report(t, ids, voice=OPERATOR, offset=0):
    i = t["i"]
    x = rows(i, 1)
    e = errors(i, t["best"])
    lines = [voice + " Columns c s f w and scaled residual."]
    for k, j in enumerate(ids):
        v = e[ids[(k + offset) % len(ids)]] / loss(i, "0")
        lines.append(" ".join(f"{u:.3f}" for u in (*x[j], v)))
    return "\n".join(lines)


def note(t):
    return report(t, worst(errors(t["i"], t["best"])))


def test_note(s, key, fn):
    r = trial(s, key, fn)
    return dict(vs_none=gain(r["states"], read("reset")["hidden"]["states"])) | r


def run(s):
    return test_note(s, "miss", note)


if __name__ == "__main__":
    main(run)
