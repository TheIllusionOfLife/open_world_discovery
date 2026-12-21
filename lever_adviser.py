from muse_session import main
from lever_field import menu, evaluate, avg
from lever_execute import answer

NAMES = {
    "cpu": [
        "cycle time",
        "minimum memory",
        "maximum memory",
        "cache",
        "minimum channels",
        "maximum channels",
    ],
    "bike": ["working day", "weather class", "temperature", "humidity", "wind speed"],
}
NOTES = {
    "cpu": [
        (
            "Chip designer: look for raw clock speed, memory ceiling and data kept close to the processor.",
            (0, 2, 3),
        ),
        (
            "Customer engineer: smallest memory configuration and the two channel limits define our installations.",
            (1, 4, 5),
        ),
    ],
    "bike": [
        (
            "Dispatcher: work schedules, broad weather type and warmth guide my fleet plans.",
            (0, 1, 2),
        ),
        ("Mechanic: riders notice heat, moisture in the air and headwinds.", (2, 3, 4)),
    ],
}


def prompt(k, j, arm):
    names = NAMES[k]
    ids = list(range(len(names)))
    order = ids[j:] + ids[:j]
    rows = "\n".join(f"{a} {names[b]}" for a, b in zip("ABCDEF", order))
    target = (
        "CPU performance on other manufacturers"
        if k == "cpu"
        else "daily bike rental total in a later year"
    )
    note = NOTES[k][arm - 1][0] if arm else "Think independently about generalization."
    return (
        f"Choose exactly three measurements for predicting whether {target} exceeds the training median. Each measurement will be binarized. {note}\n{rows}\nOnly three distinct letters together, no punctuation.",
        order,
    )


def pick(raw, order):
    txt = raw.strip()
    if (
        len(txt) != 3
        or len(set(txt)) < 3
        or not set(txt) <= set("ABCDEF"[: len(order)])
    ):
        return None
    return tuple(sorted(order[ord(c) - 65] for c in txt))


def score(k, ids):
    if ids is None:
        return evaluate(k, 3)["random"]
    return next(r["loss"] for r in menu(k, 3) if r["ids"] == ids)


def run(s):
    rows = []
    out = {}
    for k, names in NAMES.items():
        out[k] = {}
        for arm in range(3):
            data = []
            for j in range(len(names)):
                p, order = prompt(k, j, arm)
                z = s.ask("gemma", f"adviser/{k}/{arm}/{j}", p, 128, 90, think=False)
                ids = pick(answer(z), order)
                data.append(dict(k=k, arm=arm, rotation=j, ids=ids, loss=score(k, ids)))
            rows.extend(data)
            ref = NOTES[k][arm - 1][1] if arm else None
            out[k][arm] = dict(
                loss=avg(r["loss"] for r in data),
                valid=sum(r["ids"] is not None for r in data),
                distinct=len({r["ids"] for r in data if r["ids"]}),
                follow=sum(r["ids"] == ref for r in data) if arm else None,
                direct=score(k, ref) if arm else None,
            )
    return dict(metrics=out, records=rows)


if __name__ == "__main__":
    main(run)
