"""Solo deployment, no prior chat and one new intervention per trajectory task."""

import json
from statistics import mean
from random import Random
from frontier_consult import rows, ROOT
from frontier_questions import choose
from frontier_laws import lab, forecast, values, balance
from relay_content import contrast
from relay import main


def notebooks():
    return json.loads((ROOT / "frontier_consult.json").read_text())["result"]["rows"]


def notes(i):
    return notebooks()[i]["notes"] | dict(before="", fact=rows()[i]["history"])


def trial(f, seed, c, ask):
    r = lab(f, seed)
    plans = {a: [forecast(r, j, y) for y in range(2)] for j, a in enumerate("ABC")}
    v = values(r)
    scores = {a: v["ABC".index(x)] for a, x in c.items()}
    scores.update(
        uniform=mean(v),
        optimal=max(v),
        split=v[max(range(3), key=lambda j: balance(r, j))],
        voluntary=scores["live" if ask == "A" else "private"],
    )
    return dict(family=f, seed=seed, choices=c, plans=plans, values=v, scores=scores)


def summarize(blocks):
    d = {
        a: [mean(x["scores"][a] for x in b) for b in blocks]
        for a in blocks[0][0]["scores"]
    }
    return {
        a: dict(
            accuracy=mean(v),
            gain=contrast(v, d["before"]),
            live_minus=contrast(d["live"], v),
            by_family=[
                mean(x["scores"][a] for b in blocks for x in b if x["family"] == f)
                for f in ("cell", "threshold")
            ],
        )
        for a, v in d.items()
    }


def run(s):
    blocks = []
    for i, r in enumerate(notebooks()):
        memory = notes(i)
        tasks = []
        for t in range(10):
            f = ("cell", "threshold")[t % 2]
            key = f"cut/{i}/{t}"
            x = lab(f, key)
            order = list(memory)
            Random(key).shuffle(order)
            decisions = {a: choose(s, key + "/" + a, x, memory[a]) for a in order}
            tasks.append(trial(f, key, decisions, r["ask"]))
        blocks.append(tasks)
    return dict(summary=summarize(blocks), blocks=blocks)


if __name__ == "__main__":
    main(run)
