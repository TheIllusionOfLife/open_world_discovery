from muse_session import main
from muse_menus import ROOT
import json
import re

CASES = [
    ("0001", 3),
    ("0010", 0),
    ("0111", 1),
    ("0100", 2),
    ("0110", 0),
    ("1101", 3),
    ("1001", 1),
    ("1011", 2),
]


def read(name):
    x = json.loads((ROOT / f"retest_{name}.json").read_text())
    return x.get("result", x)


def clue(rule, h):
    return " ".join(f"{i:02b}={b}" for i, b in enumerate(rule) if i != h)


def parse(raw, n):
    z = raw.split()
    return (
        z if len(z) == n and all(re.fullmatch("[01]{4}", a) for a in z) else [None] * n
    )


def fits(pred, rule, h):
    return bool(pred and clue(pred, h) == clue(rule, h))


def answer(z):
    return z["raw"] if z["reason"] == "stop" and z["seconds"] <= z["limit"] else ""


def prompt(pair):
    return (
        "Maintenance worker: I logged input pair=output for two independent binary devices.\n"
        + "\n".join(clue(r, h) for r, h in pair)
        + "\nFor each device invent a plausible truth table consistent with every log. Guess the missing bit. Output all four outputs in order 00 01 10 11 as four joined bits per device. Return only two 4-bit strings separated by space."
    )


def collect(s, model):
    rows = []
    for i in range(0, len(CASES), 2):
        pair = CASES[i : i + 2]
        z = s.ask(
            model,
            f"{model}/invent/{i}",
            prompt(pair),
            384,
            120,
            think="low" if model == "muse" else False,
        )
        for (r, h), p in zip(pair, parse(answer(z), 2)):
            rows.append(
                dict(
                    rule=r,
                    h=h,
                    pred=p,
                    valid=p is not None,
                    consistent=fits(p, r, h),
                    exact=p == r,
                    zero=r[h] == "0",
                    one=r[h] == "1",
                )
            )
    return rows


def summarize(rows):
    return {
        k: sum(row[k] for row in rows)
        for k in ["valid", "consistent", "exact", "zero", "one"]
    }


def run(s):
    rows = collect(s, "muse")
    return dict(metrics=summarize(rows), records=rows)


if __name__ == "__main__":
    main(run)
