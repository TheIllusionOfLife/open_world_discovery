from statistics import mean
from relay import main
from shake_controls import panel
from shake_lab import errors, split
from shake_plateau import saved
from shake_voices import VOICES

TITLE, RULE = VOICES["designer"].split(". ", 1)
TITLE += "."


def worst(t):
    i = t["i"]
    return max(
        zip(split(i)[1], errors(i, t["best"]), strict=True), key=lambda x: abs(x[1])
    )


def feedback(t):
    r, e = worst(t)
    row = " ".join(str(round(v, 1)) for v in r)
    return f"{RULE} As the data auditor I checked the largest miss: {row}. Observed minus predicted was {e:.1f} MPa."


def omit(rows):
    xs = [r["gain"] for r in rows if r["stalled"] and r["i"] != 1]
    return round(mean(xs), 6) if xs else None


def run(s):
    out = panel(
        s,
        dict(
            title=TITLE,
            rule=RULE,
            example=[feedback(t) for t in saved("plateau")["traces"]],
        ),
    )
    rows = out["rows"] | {"designer": saved("voices")["rows"]["designer"]}
    return out | dict(without_one={a: omit(rs) for a, rs in rows.items()})


if __name__ == "__main__":
    main(run)
