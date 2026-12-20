from lens_limit import trial
from pulse_mask import hide
from pulse_readers import NOTES
from relay import main


def tags(log):
    best = 100
    result = []
    for _, v in log:
        if v is None:
            result.append("invalid")
        elif v < best:
            result.append("improved")
            best = v
        else:
            result.append("tie" if v == best else "worse")
    return result


def render(t, summary=False):
    msg = hide(t, NOTES[t["i"]])
    if summary:
        for tag in tags(t["log"]):
            msg = msg.replace("? ->", tag + " ->", 1)
    return msg


def run(s):
    return dict(
        bare=trial(s, "bare", render), tags=trial(s, "tags", lambda t: render(t, True))
    )


if __name__ == "__main__":
    main(run)
