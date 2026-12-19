"""Compare calibration encodings on a complete finite grid of evidence."""

from itertools import permutations
from statistics import mean
from relay import main
from frontier_transfer import history, POLICIES
from frontier_learn import score


def encode(order, x):
    bad = " and ".join(c for c in order if c != x)
    return dict(
        private=f"Calibration: {order} -> {x}",
        success=f"Working badge: {x}",
        exclusion=f"Ruled out badges: {bad}",
        both=f"Working badge: {x}. Ruled out badges: {bad}",
        method=f"Reuse position {1 + order.index(x)} on future instruments.",
    )


def assemble(records, get):
    result = ["A"] * 3
    for j, o, x in records:
        result[j] = get(o, x) or "A"
    return "".join(result)


def ask(s, model, key, order, msg):
    prompt = f"Badge order from left to right: {' '.join(order)}\n{msg}\nWhich POSITION works? A means first, B second, C third. Reply only A, B or C."
    return s.query(model, key, prompt, seed=630)


def run(s):
    bank = {a: {} for a in encode("ABC", "A")}
    for raw in permutations("ABC"):
        o = "".join(raw)
        for x in o:
            for a, msg in encode(o, x).items():
                bank[a][o + x] = ask(s, "26b", f"{a}/{o}/{x}", o, msg)
    rows = []
    for b, t in enumerate(POLICIES, 300):
        records = history(b, t, [0, 1, 2])
        policies = {
            a: assemble(records, lambda o, x: answers[o + x])
            for a, answers in bank.items()
        }
        rows.append(score(b, t, policies))
    summary = {
        a: dict(
            hits=sum("ABC"[k[:3].index(k[-1])] == v for k, v in d.items()),
            invalid=list(d.values()).count(None),
            accuracy=mean(r["scores"][a] for r in rows),
            perfect=sum(r["methods"][a] == r["truth"] for r in rows),
        )
        for a, d in bank.items()
    }
    return dict(summary=summary, bank=bank, rows=rows)


if __name__ == "__main__":
    main(run)
