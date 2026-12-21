from collections import Counter
from functools import cache
from lever_revision import PAIRS, points, filter_pair, question, initial, RULES
from lever_compiler import decode
from lever_execute import answer
from encore_routing import read, status
from muse_session import main

ARMS = ("again", "same", "split")


@cache
def prior(model, i, k):
    a = read("accounts")["sensitivity"][model]["records"][i][k][0]
    if a not in ("E", "Q"):
        raise ValueError("prior missing")
    return a


def prompt(i, k, arm, prev):
    p, m = question(i, k, arm)

    def phrase(x):
        letter = next(v for v in m if m[v] == x)
        return f"Your prior choice was {letter}."

    key = phrase(initial(i, k))
    if p.count(key) != 1:
        raise ValueError("prior phrase")
    return p.replace(key, phrase(prev)), m


def requests(model):
    tasks = []
    for i in range(6):
        for k in "EQ":
            for prev in dict.fromkeys([prior(model, i, k), prior("gemma", i, k)]):
                for arm in ARMS:
                    p, _ = prompt(i, k, arm, prev)
                    tasks.append((model, f"update/{model}/{i}/{k}/{prev}/{arm}", p))
    return tasks


def passes(scores):
    return (
        scores["split"] >= 10
        and scores["split"] >= max(scores["same"], scores["again"]) + 2
    )


def summarize(answers, model, source):
    rows = []
    for i, (a, b) in enumerate(PAIRS):
        for k in "EQ":
            prev = prior(source, i, k)
            q = points(a, b)[1]
            fact = RULES[a if k == "E" else b][q]
            out = dict(initial=prev, mechanical=filter_pair(a, b, prev, q, fact))
            if out["mechanical"] != k:
                raise ValueError("bad witness")
            for arm in ARMS:
                _, m = prompt(i, k, arm, prev)
                out[arm] = decode(answers[f"update/{model}/{i}/{k}/{prev}/{arm}"], m)
            rows.append(dict(i=i, k=k, out=out))

    def stats(arm):
        pairs = [(r["out"]["initial"] == r["k"], r["out"][arm] == r["k"]) for r in rows]
        return dict(
            correct=sum(y for x, y in pairs),
            gain=sum(y and not x for x, y in pairs),
            harm=sum(x and not y for x, y in pairs),
        )

    z = {a: stats(a) for a in rows[0]["out"]}
    return dict(
        metrics=z, passed=passes({k: v["correct"] for k, v in z.items()}), records=rows
    )


def run(s):
    answers = {}
    states = {}
    for model in ["muse", "gemma"]:
        states[model] = Counter()
        for _, key, p in requests(model):
            z = s.ask(
                model, key, p, 1024, 300, think="low" if model == "muse" else False
            )
            answers[key] = answer(z).strip()
            states[model][status(z, answers[key] in ["M", "N"])] += 1
    return dict(
        states=states,
        muse=summarize(answers, "muse", "muse"),
        shared=summarize(answers, "muse", "gemma"),
        gemma=summarize(answers, "gemma", "gemma"),
    )


if __name__ == "__main__":
    main(run)
