from statistics import mean
from random import Random
from pathlib import Path
import json
from relay import main
from shake_lab import evaluate, BLOCKS, split

ROOT = Path(__file__).parent / "evidence"


def saved(name):
    return json.loads((ROOT / f"shake_{name}.json").read_text())["result"]


def initial(i):
    return dict(i=i, best="0", loss=evaluate(i, "0"), history=[])


def update(state, raw):
    expr = raw.strip().strip("`").strip()
    try:
        loss = evaluate(state["i"], expr)
    except ValueError:
        loss = None
    win = loss is not None and loss < state["loss"]
    rec = dict(expr=expr, loss=loss, win=win)
    return dict(
        i=state["i"],
        best=expr if win else state["best"],
        loss=loss if win else state["loss"],
        history=state["history"] + [rec],
    )


def stalled(losses):
    return round(losses[2] - losses[5], 6) < 0.05


def prompt(state, step, note):
    role = [
        "inventor exploring new explanations",
        "critic testing the previous scientist's assumptions",
    ][step % 2]
    sample = Random(f"specimen/{state['i']}").sample(split(state["i"])[1], 5)
    text = "\n".join(" ".join(str(round(v, 1)) for v in row) for row in sample)
    log = "\n".join(f"{r['expr'][:100]} -> {r['loss']}" for r in state["history"])
    return f"""You are the {role} in a two-person lab. Predict concrete strength in MPa from cement c, slag s, fly ash f, water w, superplasticizer p, coarse aggregate g, fine aggregate n (kg/m3), age a (days). A linear fit includes all inputs and log(1+a). Propose ONE extra nonlinear feature. Each candidate is refit separately. Smaller validation RMSE wins.
Examples c s f w p g n a MPa:
{text}
Shared proposals and RMSE (None invalid):
{log}
Incumbent {state["best"]} RMSE {state["loss"]}.
Incoming note (optional, may be wrong): {note}
Return ONLY one new expression under 100 characters using c s f w p g n a, numbers 0..1000, + - * / parentheses, log(x), sqrt(x), abs(x), min(x,y), max(x,y). No exponents, no text."""


def step(s, key, state, note=""):
    msg = prompt(state, len(state["history"]), note)
    return update(state, s.query("26b", key, msg, "note", 52))


def run(s):
    traces = []
    for i in BLOCKS:
        state = initial(i)
        curve = []
        for t in range(6):
            state = step(s, f"{i}/{t}", state)
            curve.append(state["loss"])
        traces.append(state | dict(curve=curve, stalled=stalled(curve)))
    return dict(
        plateaus=[x["i"] for x in traces if x["stalled"]],
        valid=sum(r["loss"] is not None for x in traces for r in x["history"]),
        trajectory=[round(mean(x["curve"][t] for x in traces), 6) for t in range(6)],
        traces=traces,
    )


if __name__ == "__main__":
    main(run)
