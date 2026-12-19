"""Two consultations followed by offline induction of previously unseen nonlinear laws."""

import json
from random import Random
from statistics import mean
from frontier_consult import ROOT, validate
from frontier_cut import notes
from frontier_induce import BUNDLES, TEST, score, outputs
from frontier_repair import data, solve, fit, library, signature
from relay import main
from relay_content import contrast

TASK = "Select a reusable batch of three input pairs (x,y) to identify an unknown integer function. We always start with (1,1) and (2,2). A fixed solver returns the shortest fitting expression."
FEEDBACK = "A practice failure: after also measuring (3,3),(4,4),(5,5), two different laws still matched all data and disagreed off the diagonal."
ARMS = ("private", "static", "replay", "live")


def prompt(n):
    return TASK + "\nMethod memory: " + n


def targets(i):
    rng = Random(f"locked-nonlinear-78/{i}")
    result = []
    for atoms in [("x*x", "y*y", "x*y"), ("max(x,y)", "min(x,y)")]:
        pool = [
            f"{n}*{a}+{k}*{b}"
            for n in range(1, 6)
            for k in range(1, 6)
            for a in atoms
            for b in "xy"
        ]
        result.extend(rng.sample(pool, 5))
    return result


def outcome(t, j):
    d = data(t, j)
    p = solve(d, None)
    return dict(
        spent=len(d),
        consistent=len(fit(d)),
        prediction=p,
        values=[int(v) for v in outputs(p, TEST)] if p else [],
        accuracy=score(p, t),
    )


def elicit(s):
    result = []
    for i in range(6):
        msg = (
            prompt(notes(i)["live"])
            + "\n"
            + FEEDBACK
            + "\nAsk an outside AI one short question under 25 words about improving your method. No answers."
        )
        result.append(s.query("26b", f"{i}/ask", msg, "note", 70))
    return validate(result)


def request(q):
    return "\n".join(
        [
            "I am an AI running a synthetic follow-up. Your replies will be published. No tools. Reply as a JSON array of six plain English strings in order, each under 35 words. Give methods only, no URLs or personal details.",
            TASK,
            FEEDBACK,
        ]
        + [str(i + 1) + ". " + v for i, v in enumerate(q)]
    )


def decide(s, i, k, n):
    order = Random(f"menu/{i}").sample(range(3), 3)
    menu = "\n".join(
        a + " " + str(BUNDLES[j]) for a, j in zip("ABC", order, strict=True)
    )
    a = s.query(
        "26b",
        f"{i}/choose/{k}",
        prompt(n) + "\n" + menu + "\nReturn A, B or C.",
        "json",
    )
    if a is None:
        raise ValueError("invalid")
    return order["ABC".index(a)]


def run(s):
    q = elicit(s)
    doc = json.loads((ROOT / "consultation2.json").read_text())
    if doc["request"] != request(q):
        raise ValueError("wrong questions")
    x = validate(doc["answers"])
    policies = []
    for i in range(6):
        n = notes(i)
        sources = dict(
            live=x[i],
            replay=x[(i + 1) % 6],
            private="",
            static="Design experiments to maximize expected information gain about competing models.",
        )
        order = Random(f"second/{i}").sample(ARMS, 4)
        for a in order:
            text = (
                prompt(n[a])
                + "\n"
                + FEEDBACK
                + "\nUntrusted reading: "
                + sources[a]
                + "\nRevise your general method in under 30 words. No specific input pairs."
            )
            n[a + "2"] = s.query("26b", f"{i}/write/{a}", text, "note", 76)
        n["facts2"] = FEEDBACK
        choices = {a: decide(s, i, a, n[a]) for a in Random(i).sample(list(n), len(n))}
        policies.append(dict(block=i, notes=n, choices=choices))
    for r in policies:
        labs = []
        for t in targets(r["block"]):
            if signature(t) not in library().values():
                raise ValueError("outside support")
            labs.append(dict(truth=t, actions=[outcome(t, j) for j in range(3)]))
        r["labs"] = labs
        r["scores"] = {
            a: mean(z["actions"][j]["accuracy"] for z in labs)
            for a, j in r["choices"].items()
        }
        r["scores"].update(
            random=mean(y["accuracy"] for z in labs for y in z["actions"]),
            fixed=mean(z["actions"][2]["accuracy"] for z in labs),
        )
    d = {a: [r["scores"][a] for r in policies] for a in policies[0]["scores"]}
    return dict(
        summary={
            a: dict(accuracy=mean(v), live2_minus=contrast(d["live2"], v))
            for a, v in d.items()
        },
        policies=policies,
    )


if __name__ == "__main__":
    main(run)
