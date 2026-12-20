import re
from relay import main
from lens_start import read
from lens_world import SOURCE

ARMS = ("none", "plain", "tested")


def valid(s):
    return 0 < len(s.split()) <= 24 and not re.search(
        r"\d|[*/=+^()<>]|\b[csfw]\b|\w-\w-\w", s, re.I
    )


def diagnostic(i):
    r = read("remove")["records"][i]
    if r["simple"] is None:
        return ""
    return f"Removing an operation from {r['expr']}, the best simplification was {r['simple']} with error {r['simple_loss']}.\n"


def prompt(arm, i):
    t = read("after")["groups"]["none" if arm == "none" else "inspector"][i]
    log = "\n".join(f"{x[:100]} -> {v}" for x, v in t["log"])
    return f"""Seven attempts to improve a linear model by adding one feature. Lower error wins. Baseline 100. None means invalid.
{log}
Best: {t["best"]} at {t["loss"]}.
{diagnostic(i) if arm == "tested" else ""}Give one reusable search heuristic for a new problem with different columns. At most 24 English words. No formulas, variable names, or numbers. Return only the heuristic."""


def stats(notes):
    def count(p):
        return sum(bool(re.search(p, n, re.I)) for n in notes)

    return dict(
        valid=sum(map(bool, notes)),
        interaction=count("product|multipli|multiply|interact|pairwise"),
        simple=count("simpl|reduc|fewer|parsimon"),
    )


def run(s):
    notes = {}
    for a in ARMS:
        group = []
        for i in SOURCE:
            msg = s.query("26b", f"{a}/{i}", prompt(a, i), "note", 64)
            group.append(msg if valid(msg) else "")
        notes[a] = group
    return dict(metrics={a: stats(group) for a, group in notes.items()}, notes=notes)


if __name__ == "__main__":
    main(run)
