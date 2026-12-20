from relay import main
from random import Random
from statistics import mean
from forge_author import VARS, choices, avg, parse


def utility(i, x):
    a = x[i % 4]
    b = x[(i + 1) % 4]
    return round(a * (b if i < 4 else 1 - b), 8)


def sample(i, corr, n=128, tag="test"):
    rng = Random(f"lab/{tag}/{i}/{corr}")

    def row():
        u = rng.random()
        return [
            round(0.7 * u + 0.3 * rng.random() if corr else rng.random(), 4)
            for _ in range(4)
        ]

    return [[row() for _ in range(3)] for _ in range(n)]


def regret(e, i, rows):
    def trial(x):
        vs = [utility(i, r) for r in x]
        return max(vs) - mean(vs[j] for j in choices(e, dict(x=x)))

    return avg(100 * trial(x) for x in rows)


def clue(i):
    a, b = VARS[i % 4], VARS[(i + 1) % 4]
    return f"As field engineer: {a} gives the possible gain. {b} is the fraction " + (
        "realized." if i < 4 else "lost."
    )


def write(s, key, n):
    return s.query(
        "26b",
        key,
        "Output one arithmetic expression only. Score a measurement from features D C S T between 0 and 1. Higher is better. Use only those variables, single digits, + - * and parentheses. "
        + n
        + " Formula only.",
        "note",
        24,
    )


def examples(i):
    return "D C S T -> value: " + "; ".join(
        " ".join(map(str, r)) + f" -> {utility(i, r):.4f}"
        for r in sample(i, False, 4, "examples")[0]
        + sample(i, False, 4, "examples")[1][:1]
    )


def assess(i, ps, tag="test"):
    return {
        k: {a: regret(e, i, x) for a, e in ps.items()}
        for k, x in (
            ("plain", sample(i, False, tag=tag)),
            ("shift", sample(i, True, tag=tag)),
        )
    }


def report(rs):
    return {
        k: {a: avg(r["loss"][k][a] for r in rs) for a in rs[0]["plans"]}
        for k in ("plain", "shift")
    }


def run(s):
    default = write(s, "solo", "")
    rs = []
    for i in range(8):
        ps = {
            a: write(s, f"{i}/{a}", n)
            for a, n in dict(
                real=clue(i),
                false=clue((i + 2) % 4 + 4 * (i // 4)),
                examples=examples(i),
            ).items()
        } | dict(solo=default, cover="C")
        rs.append(
            dict(
                i=i,
                plans=ps,
                loss=assess(i, ps),
                invalid=[a for a, e in ps.items() if not parse(e)],
            )
        )
    return dict(
        metrics=report(rs),
        wins=sum(
            t["real"] < min(t["solo"], t["false"])
            for t in (r["loss"]["plain"] for r in rs)
        ),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
