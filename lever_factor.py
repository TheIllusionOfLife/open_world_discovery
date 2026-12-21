from muse_session import main
import json
from lever_branch import ROOT
from lever_advice import RULES, NOTES, IDS, PAIRS, prompt, parse, answer, compare

SWAP = {
    "E": NOTES["E"].replace("Mechanic:", "Inspection chief:"),
    "Q": NOTES["Q"].replace("Inspection chief:", "Mechanic:"),
}


def clean(raw):
    return parse("".join(raw.split()), 1)[0]


def project(k, p):
    return (
        "".join(RULES[k][i] if i in IDS else b for i, b in enumerate(p)) if p else None
    )


def cells():
    return {
        r["key"]: clean(answer(r))
        for r in map(json.loads, (ROOT / "lever_advice.jsonl").read_text().splitlines())
    }


def run(s):
    old = cells()
    rows = {}
    flips = 0
    for a, b in PAIRS:
        grid = {}
        for r in "EQ":
            z = s.ask(
                "gemma", f"factor/{a}/{r}", prompt(a, r, SWAP), 128, 90, think=False
            )
            grid[r, r] = old[f"advice/{a}/{r}"]
            other = "Q" if r == "E" else "E"
            grid[other, r] = clean(answer(z))
            flips += grid[r, r] != grid[other, r]
        for k, v in [(a, b), (b, a)]:
            out = dict(self=old[f"advice/{a}/self"], original=grid[k[0], k[0]])
            for title in "EQ":
                out[title + "_right"] = grid[title, k[0]]
                out[title + "_wrong"] = grid[title, v[0]]
            rows[k] = out
    fixed = {k: {a: project(k, p) for a, p in v.items()} for k, v in rows.items()}
    return dict(
        metrics=compare(rows), changed=flips, projected=compare(fixed), records=rows
    )


if __name__ == "__main__":
    main(run)
