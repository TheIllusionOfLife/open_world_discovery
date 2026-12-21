from collections import Counter
from encore_routing import query, status, paired
from lever_execute import answer
from muse_session import main

PANELS = ("KTV", "PHD", "JWF", "ZBN")


def plan(labels, reverse):
    rows = [
        f"{a}={b}" for a, b in zip(labels, ("switch", "left", "right"), strict=True)
    ]
    if reverse:
        rows.reverse()
    return (
        "First test the switch. Then test left if it reads 0, right if it reads 1. Panel: "
        + ", ".join(rows)
        + "."
    )


def follow(p, first, b):
    return f"{p}\nYour first: {first}. Observed switch result = {b}. Which test next? Reply with its letter only."


def choice(raw, labels):
    v = raw.strip()
    return v if len(v) == 1 and v in labels else None


def credit(labels, actions):
    good = actions[0] == labels[0]
    return [good and a == b for a, b in zip(actions, labels, strict=True)]


def run(s):
    data = {}
    for model in ["gemma", "muse"]:
        rows = []
        for i, labels in enumerate(PANELS):
            for rev in range(2):
                p = plan(labels, rev)
                states = []

                def ask(key, text):
                    z = query(s, model, f"interact/{model}/{i}/{rev}/{key}", text, 1024)
                    a = choice(answer(z), labels)
                    states.append(status(z, a is not None))
                    return a

                first = ask(
                    "start", p + " Which test first? Reply with its letter only."
                )
                after = (
                    [ask(b, follow(p, first, b)) for b in (0, 1)]
                    if first == labels[0]
                    else [None, None]
                )
                actions = [first, *after]
                rows.append(
                    dict(
                        panel=labels,
                        reverse=rev,
                        actions=actions,
                        hits=credit(labels, actions),
                        states=states,
                    )
                )
        ok = [all(v["hits"]) for v in rows]
        data[model] = dict(
            steps=list(map(sum, zip(*(v["hits"] for v in rows)))),
            both=sum(ok),
            stable=sum(a and b for a, b in zip(ok[::2], ok[1::2])),
            states=Counter(t for v in rows for t in v["states"]),
            records=rows,
        )
    data["paired"] = paired(
        *[[all(v["hits"]) for v in data[k]["records"]] for k in ("muse", "gemma")]
    )
    return data


if __name__ == "__main__":
    main(run)
