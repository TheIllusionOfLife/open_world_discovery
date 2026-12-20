from itertools import combinations
from functools import cache
from statistics import mean
from probe_invent import GATES, POOL, HELD, PAIRS, world, prompt, plan, forecasts, avg
from relay import main


@cache
def missing(g, pairs):
    ids = [i for i, p in enumerate(PAIRS) if "".join(p) not in pairs]
    return [tuple(forecasts(g, x)[j] for j in ids) for x in POOL + HELD]


def evaluate(w, ids):
    ids = [j for j in ids if j is not None]
    m = missing(w["g"], tuple(w["pairs"]))
    known = w["tests"] + w["future"]
    flip = [tuple(1 - x for x in r) for r in known]
    rates = []
    scores = []
    for truth in (known, m, flip):
        losses = []
        count = 0
        for h in range(len(truth[0])):
            left = [j for j in range(6) if all(known[k][j] == truth[k][h] for k in ids)]
            if not left:
                count += 1
                losses.append(25)
            else:
                losses.append(
                    100
                    * sum(
                        (sum(c[j] for j in left) / len(left) - truth[16 + t][h]) ** 2
                        for t, c in enumerate(w["future"])
                    )
                    / 16
                )
        rates.append(count / len(truth[0]))
        scores.append(mean(losses))
    return dict(
        total=avg(scores),
        known=scores[0],
        other=scores[1],
        inverted=scores[2],
        known_false=rates[0],
        missing=rates[1],
        flip=rates[2],
    )


def combine(rows):
    return {k: avg(r[k] for r in rows) for k in rows[0]}


def run(s):
    arms = dict(
        wiring="",
        service="As maintenance staff, I suspect an unlisted pair or an inverted output. Design for detecting these faults.",
        chief="I supervise inspection. Include a sanity check for output inversion and also distinguish as many listed pairs as possible.",
    )
    records = []
    for g in GATES:
        for i in range(6):
            w = world(g, i, "fault")
            scores = {}
            plans = {}
            for a, n in arms.items():
                ids = plan(s.query("26b", f"{g}/{i}/{a}", prompt(w, n), "note", 32))
                plans[a] = ids
                scores[a] = evaluate(w, ids)
            all_scores = [evaluate(w, p) for p in combinations(range(16), 3)]
            scores.update(
                fixed=evaluate(w, [0, 1, 2]),
                uniform=combine(all_scores),
                best=min(all_scores, key=lambda r: r["total"]),
            )
            records.append(dict(g=g, i=i, scores=scores, plans=plans))
    return dict(
        metrics={a: combine([r["scores"][a] for r in records]) for a in scores},
        records=records,
    )


if __name__ == "__main__":
    main(run)
