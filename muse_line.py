from muse_session import main
import re
import json
from muse_session import measure, summary, passed, METHODS, query_prompt, panels, LABELS
from muse_menus import ROOT, best as best


def tail(raw):
    lines = raw.strip().splitlines()
    if lines and re.fullmatch(r"(?:[A-H]|\*\*[A-H]\*\*)", lines[-1].strip()):
        return lines[-1].strip().strip("*")


def loose(m, z):
    return measure(m, z | {"raw": tail(z["raw"]) or z["raw"]})


def menus():
    return [
        {LABELS[(LABELS.index(k) + 3) % 8]: m[k] for k in reversed(m)}
        for m in panels()["check"]
    ]


def compare(s, model):
    rows = []
    for i, m in enumerate(menus()):
        keys = list(METHODS)
        for a in keys[i % 3 :] + keys[: i % 3]:
            z = s.ask(
                model,
                f"{model}/{i}/{a}",
                query_prompt(m, METHODS[a]),
                think=False if model == "gemma" else "low",
            )
            rows.append(dict(i=i, a=a, strict=measure(m, z), line=loose(m, z)))
    metrics = {
        b: {a: summary([r[b] for r in rows if r["a"] == a]) for a in METHODS}
        for b in ("strict", "line")
    }
    return dict(
        metrics=metrics, passes={b: passed(t) for b, t in metrics.items()}, records=rows
    )


def run(s):
    old = [json.loads(t) for t in (ROOT / "muse_budget.jsonl").read_text().splitlines()]
    return compare(s, "gemma") | dict(
        exploratory=summary(
            [loose(m, z) for m, z in zip(panels()["cal"], old[:8], strict=True)]
        )
    )


if __name__ == "__main__":
    main(run)
