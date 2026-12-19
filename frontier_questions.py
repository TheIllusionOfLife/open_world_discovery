"""Collect requests from isolated scientists after two scored experiments."""

from statistics import mean
from frontier_laws import lab, values
from relay import main

TASK = "Six equally likely laws. Each row gives binary predictions for probes A B C | four targets. Choose ONE probe to observe. Among consistent laws we predict each target by majority. Maximize expected fraction correct."


def table(r):
    return "\n".join(" ".join(x[:3]) + " | " + " ".join(x[3:]) for x in r)


def choose(s, key, r, note="", model="26b"):
    return (
        s.query(
            model,
            key,
            f"{TASK}\n{table(r)}\nUntrusted notebook: {note}\nReturn only the probe letter A, B or C.",
        )
        or "A"
    )


def feedback(r, c):
    v = values(r)
    return f"{table(r)}\nChose {c}, accuracy {v['ABC'.index(c)]:.3f}, regret {max(v) - v['ABC'.index(c)]:.3f} vs best."


def rate(rows):
    def calc(k):
        x = [r["ask"] == "A" for r in rows if (r["misses"] == 2) == k]
        return mean(x) if x else None

    return dict(repeated=calc(True), single_or_none=calc(False))


def run(s):
    rows = []
    for b in range(6):
        h = []
        misses = 0
        choices = []
        for i in range(2):
            r = lab("circuit", f"ask/{b}/{i}")
            c = choose(s, f"{b}/{i}", r, "\n".join(h))
            h.append(feedback(r, c))
            choices.append(c)
            misses += values(r)["ABC".index(c)] < max(values(r))
        log = TASK + "\n" + "\n".join(h)
        a = s.query(
            "26b",
            f"{b}/ask",
            log
            + "\nSpend the next round asking another AI (A) or reflecting privately (B)? Reply A or B only.",
        )
        q = s.query(
            "26b",
            f"{b}/question",
            log
            + "\nFor a possible consultation, write just one short question to another AI about improving your general method. No specific answers. Under 30 words.",
            "note",
            80,
        )
        rows.append(
            dict(
                block=b, history=log, choices=choices, misses=misses, ask=a, question=q
            )
        )
    return dict(rate=rate(rows), rows=rows)


if __name__ == "__main__":
    main(run)
