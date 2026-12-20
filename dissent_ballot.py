from relay import main
from random import Random
from statistics import median
from math import comb
from dissent_field import DEV, ds, split, avg, draw, errors, pick
from dissent_ring import report

RULES = dict(
    balance="maximize minority vote across predictors",
    cover="maximize reduction in distance to target population",
    spread="maximize local label spread",
)
ADVICE = "I run surveys. When forecasts split evenly, I recommend measuring there."


def training(i):
    return i < 12


def minority(values, order):
    cut = median(values)
    n = len(order)
    yes = sum(n - j - 1 for j, h in enumerate(order) if values[h] > cut)
    count = comb(n, 2)
    return min(yes, count - yes) / count


def options(t, distance=ds):
    k = t["k"]
    ids = t["base"]
    values = [split(k)[0][i][-1] for i in ids]

    def ballot(j):
        d = distance(k, 0)[j]
        return minority(
            values, sorted(range(len(ids)), key=lambda a: (d[ids[a]], ids[a]))
        )

    return [
        [avg(ballot(j) for j in b), o[1], o[2]]
        for b, o in zip(t["batches"], t["options"], strict=True)
    ]


def episode(k, p, i, ns=(3,)):
    t = draw(k, p, i + 6000)
    table = options(t)
    choices = {a: pick(table, j) for j, a in enumerate(RULES)}
    e = errors(t, ns)
    scores = {
        n: {a: vs[j] for a, j in choices.items()}
        | dict(uniform=avg(vs), best=min(vs), keep=100)
        for n, vs in e.items()
    }
    return dict(
        k=k,
        p=p,
        i=i,
        choices=choices,
        table=table,
        errors=e,
        scores=scores,
        loss=scores["3"],
    )


def codebook(i):
    v = list(RULES)
    Random(f"ballot/{i}").shuffle(v)
    return dict(zip("ABC", v, strict=True))


def decode(a, b):
    return b.get(a, "uniform")


def decision(s, key, b, n):
    opts = " ".join(f"{a} {RULES[j]}." for a, j in b.items())
    ans = s.query(
        "26b",
        key,
        "Answer one letter only. Save a rule for buying three labels for nearest neighbor regression. Minimize future error. "
        + opts
        + " "
        + n
        + " A, B or C only.",
        "note",
        8,
    )
    return decode(ans, b)


def ledger(train, b):
    return "Measured mean errors: " + " ".join(
        f"{a} {train[j]:.3f}" for a, j in b.items()
    )


def write(s, i, train):
    b = codebook(i)
    log = ledger(train, b)
    arms = dict(solo="", survey=ADVICE, log=log, both=log + " " + ADVICE)
    choices = {a: decision(s, f"{i}/{a}", b, n) for a, n in arms.items()}
    text = " ".join(f"{a} {RULES[j]}." for a, j in b.items())
    note = s.query(
        "26b",
        f"{i}/note",
        "Write a portable recommendation for a new lab under 18 words. Name the sampling method, no letters. Minimize prediction error. "
        + text
        + " "
        + arms["both"],
        "note",
        48,
    )
    return dict(i=i, choices=choices, note=note)


def apply(records, metrics):
    return {
        a: avg(metrics[r["choices"][a]] for r in records) for a in records[0]["choices"]
    }


def run(s):
    rs = [episode(k, p, i) for k in DEV for p in range(1, 5) for i in range(24)]
    train = report([t for t in rs if training(t["i"])])
    winner = min(RULES, key=train.get)
    records = [write(s, i, train) for i in range(8)]
    test = {
        k: report([t for t in rs if t["k"] == k and not training(t["i"])]) for k in DEV
    }
    return dict(
        train=train,
        winner=winner,
        test=test,
        deploy={k: apply(records, v) for k, v in test.items()},
        records=records,
        rows=rs,
    )


if __name__ == "__main__":
    main(run)
