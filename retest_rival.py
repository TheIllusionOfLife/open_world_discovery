from muse_session import main
import re
from retest_invent import CASES, fits, answer, clue


def judge(raw, r, h):
    m = re.fullmatch(r"([01]{4})\s+([01]{4})\s+([01]{2})", raw.strip())
    a, b, q = m.groups() if m else (None, None, None)
    good = fits(a, r, h) and fits(b, r, h)
    split = bool(m and a[int(q, 2)] != b[int(q, 2)])
    return dict(
        valid=bool(m),
        consistent=good,
        split=split,
        cover=r in (a, b),
        success=good and split and r in (a, b),
    )


def baseline(r, h):
    return " ".join(r[:h] + b + r[h + 1 :] for b in "01") + f" {h:02b}"


def task(r, h):
    return f"Auditor: these are input pair=output logs for a binary device. {clue(r, h)}. Give two DIFFERENT truth tables both obeying every reading. For each write four joined output bits in order 00 01 10 11. Then specify the two-bit INPUT where they disagree for my next test. Output only three space-separated strings (4 bits, 4 bits, 2 bits)."


def collect(s, model):
    rows = []
    for r, h in CASES[1::2]:
        z = s.ask(
            model,
            f"{model}/rival/{r}",
            task(r, h),
            384,
            120,
            think="low" if model == "muse" else False,
        )
        rows.append(dict(rule=r, h=h, **judge(answer(z), r, h)))
    return rows


def run(s):
    rows = collect(s, "muse")
    return dict(
        metrics={k: sum(a[k] for a in rows) for k in judge("", *CASES[0])},
        random_rate=2 / (16 * 15 * 4),
        mechanical=sum(judge(baseline(r, h), r, h)["success"] for r, h in CASES[1::2]),
        records=rows,
    )


if __name__ == "__main__":
    main(run)
