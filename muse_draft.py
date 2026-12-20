from muse_session import main
import re
from muse_arena import POLICIES, world, cost, avg
from muse_session import MODELS

DESC = dict(
    B="split remaining laws into equal size groups as closely as possible",
    V="minimize expected errors on targets right after this one test",
    R="isolate the smallest nonempty group of laws",
)


def order(i):
    return ("BVR" * 2)[i : i + 3]


def encode(t, i):
    return "".join("XYZ"[order(i).index(a)] for a in t)


def parse(raw, i):
    lines = raw.strip().splitlines()
    if lines and re.fullmatch(r"(?:[XYZ]{2}|\*\*[XYZ]{2}\*\*)", lines[-1].strip()):
        return "".join(order(i)["XYZ".index(a)] for a in lines[-1].strip().strip("*"))


def task(i):
    return (
        "Choose a reusable plan. Eight equally likely laws, eight binary tests, three binary targets. Two different tests, each observation eliminates inconsistent laws. Then majority vote predicts each target. Minimize final prediction errors. Each step runs a strategy on the remaining laws. "
        + ". ".join(encode(a, i) + " = " + DESC[a] for a in order(i))
        + ". Repeats allowed for strategies. "
    )


END = "Output ONLY two letters from XYZ together, one strategy per step."


def ask(s, model, key, i, note):
    z = s.ask(
        model, key, task(i) + note + END, think=False if model == "gemma" else "low"
    )
    return (
        parse(z["raw"], i)
        if z["reason"] == "stop" and z["seconds"] <= z["limit"]
        else None
    )


def diagnose(p, table):
    return [
        max(range(len(table)), key=lambda i: table[i][p] - min(table[i].values())),
        max(range(len(table)), key=lambda i: max(table[i].values()) - table[i][p]),
    ]


def training():
    return [{p: cost(*world("training", i), p) for p in POLICIES} for i in range(8)]


def run(s):
    t = training()
    rates = {a: avg(r[a] for r in t) for a in POLICIES}
    rows = []
    for m in MODELS:
        for i in range(3):
            p = ask(s, m, f"{m}/{i}", i, "")
            a = p or "BB"
            rows.append(
                dict(
                    model=m,
                    i=i,
                    valid=bool(p),
                    p=a,
                    loss=rates[a],
                    examples=diagnose(a, t),
                )
            )
    return dict(metrics=rates, records=rows, train=t)


if __name__ == "__main__":
    main(run)
