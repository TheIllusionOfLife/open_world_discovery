from collections import Counter
from encore_accounts import count
from encore_routing import status, read
from lever_compiler import decode
from lever_decision import GRID, IDS, RULES, means, result, winner
from lever_execute import answer
from lever_final import ask, note, evaluate, properties
from muse_session import main


def calibrate(signals):
    metrics = {
        p: means(
            [
                result("decision", IDS, k, sig, p)
                for k in RULES
                for r in signals
                for sig in r[k[0]]
            ]
        )
        for p in GRID
    }
    return dict(
        metrics=metrics, selected=winner({p: v["loss"] for p, v in metrics.items()})
    )


def specs(model):
    for i in range(6):
        for k in "EQ":
            for j in range(2):
                prompt, options = ask(note(i, k), j)
                yield i, k, f"transfer/{model}/{i}/{k}/{j}", prompt, options


def requests(model):
    return [(model, key, prompt) for _, _, key, prompt, _ in specs(model)]


def collect(s, model):
    signals = [dict(E=[], Q=[]) for _ in range(6)]
    states = Counter()
    for i, k, key, prompt, options in specs(model):
        z = s.ask(
            model, key, prompt, 1024, 300, think="low" if model == "muse" else False
        )
        sig = decode(answer(z), options)
        states[status(z, sig is not None)] += 1
        signals[i][k].append(sig)
    return dict(**count(signals), signals=signals, states=states)


def run(s):
    if any(properties(t) != [k[0] == "Q"] * 6 for k, t in RULES.items()):
        raise ValueError("property")
    dev = read("accounts")
    out = {}
    for model in ("muse", "gemma"):
        recovered = calibrate(dev["sensitivity"][model]["records"])
        primary = calibrate(dev[model]["records"])
        out[model] = dict(calibration=recovered, calibration90=primary)
    for model, row in out.items():
        row.update(collect(s, model))
        row["evaluation"] = evaluate(row["signals"], row["calibration"]["selected"])
        alt = row["calibration90"]["selected"]
        check = (
            row["evaluation"]
            if alt == row["calibration"]["selected"]
            else evaluate(row["signals"], alt)
        )
        row["check90"] = {k: check[k] for k in ("metrics", "gaps", "accepted")}
    return out


if __name__ == "__main__":
    main(run)
