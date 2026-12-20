from probe_field import DOMAINS, distance, evaluate, split, draw, index, avg
from relay import main


def neighbors(ids, j, d):
    return sorted((h for h in ids if h != j), key=lambda h: (d[h], h))[:3]


def loo(k, base, batch):
    src = split(k)[0]

    def error(j, ids):
        near = neighbors(ids, j, distance(k, 0)[j])
        return abs(src[j][2] - sum(src[h][2] for h in near) / 3)

    return [(error(j, base), error(j, base + batch)) for j in base]


def cost(take, v):
    return v if take else 100


def episode(s, k, i):
    d = draw(k, i, 1)
    j = index(d["options"], 1)
    base = d["base"]
    batch = d["batches"][j]
    cv = loo(k, base, batch)
    delta = round(100 * (1 - sum(y for x, y in cv) / sum(x for x, y in cv)), 6)
    wins = sum(y < x for x, y in cv)
    losses = sum(y > x for x, y in cv)
    decisions = dict(always=True, never=False, mean=delta > 0, majority=wins > 6)
    answers = {}
    if i < 16:
        for a, n in dict(
            solo="",
            ops="As operations manager I expect a new population. Check whether the improvement is widespread or just one case.",
        ).items():
            p = f"""Three new labels bought. Validation on twelve older cases: error reduction {delta:.2f} percent, improved {wins}, worsened {losses}. New population. Minimize future MAE. {n} A use new labels, B keep old predictor. Reply A or B only."""
            ans = s.query("26b", f"{k}/{i}/{a}", p, "note", 8)
            answers[a] = ans
            decisions[a] = ans == "A"
    ratio = round(100 * evaluate(k, 2, base + batch) / evaluate(k, 2, base), 6)
    decisions["oracle"] = ratio < 100
    return dict(
        i=i,
        k=k,
        j=j,
        delta=delta,
        wins=wins,
        losses=losses,
        actual=ratio,
        take=decisions,
        answers=answers,
    )


def report(rows):
    out = {}
    for a in rows[0]["take"]:
        if a not in rows[-1]["take"]:
            continue
        selected = [r for r in rows if r["take"][a]]
        out[a] = dict(
            error=avg(cost(r["take"][a], r["actual"]) for r in rows),
            used=len(selected),
            harm=sum(r["actual"] > 100 for r in selected),
            missed=sum(not r["take"][a] and r["actual"] < 100 for r in rows),
        )
    return out


def run(s):
    rows = {k: [episode(s, k, i) for i in range(96)] for k in DOMAINS}
    return dict(
        all={k: report(rs) for k, rs in rows.items()},
        subset={k: report(rs[:16]) for k, rs in rows.items()},
        records=rows,
    )


if __name__ == "__main__":
    main(run)
