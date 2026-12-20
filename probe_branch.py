from itertools import product
from functools import cache
from probe_design import lab, risk, avg, bits, ABC, summarize
from probe_goal import parse
from relay import main


def play(w, pair):
    total = 0
    for b, j in enumerate(pair):
        ids = [h for h, x in enumerate(w["first"]) if x == b]
        total += len(ids) * risk(w["future"], [w["tests"][j]], ids)
    return total / 6


def bounds(w):
    return min(play(w, [j, j]) for j in range(3)), min(
        play(w, p) for p in product(range(3), repeat=2)
    )


@cache
def case(i):
    for k in range(1000):
        w = lab(i, f"adaptive-{k}")
        first = next(c for c in w["future"] if sum(c) in (2, 3, 4))
        w["future"].remove(first)
        w.update(first=first, draws=k + 1)
        f, a = bounds(w)
        if f - a >= 1:
            return w
    raise ValueError(i)


def question(w, b, clerk):
    ids = [h for h, v in enumerate(w["first"]) if not clerk or v == b]
    menu = " ".join(
        f"{a}={bits(c[j] for j in ids)}" for a, c in zip(ABC, w["tests"], strict=True)
    )
    if clerk:
        history = "I am the records clerk. Only the surviving hypotheses are shown."
    else:
        history = f"First test predictions {bits(w['first'])}. " + (
            "Commit before seeing it."
            if b is None
            else f"Actual bit {b}. Exclude inconsistent hypotheses."
        )
    return f"One digit per equally likely hypothesis. {history} Second test predictions: {menu}. Choose one to narrow the remaining hypotheses and predict other settings. One letter only."


def run(s):
    records = []
    invalid = 0
    for i in range(12):
        w = case(i)
        f, a = bounds(w)
        loss = dict(
            best_fixed=f,
            best_adaptive=a,
            uniform=avg(play(w, [j, j]) for j in range(3)),
        )
        picks = {}
        for arm in ("commit", "raw", "clerk"):
            pair = []
            for b in [None] if arm == "commit" else [0, 1]:
                ans = parse(
                    s.query(
                        "26b",
                        f"{i}/{arm}/{b}",
                        question(w, b, arm == "clerk"),
                        "note",
                        8,
                    )
                )
                invalid += ans is None
                pair.append(ABC.index(ans or "A"))
            if len(pair) == 1:
                pair *= 2
            loss[arm] = play(w, pair)
            if arm != "commit":
                loss[arm + "_reversed"] = play(w, pair[::-1])
            picks[arm] = pair
        records.append(dict(i=i, loss=loss, picks=picks))
    return dict(
        scores=summarize(records),
        invalid=invalid,
        draws=sum(case(i)["draws"] for i in range(12)),
        switches={
            a: sum(len(set(t["picks"][a])) == 2 for t in records)
            for a in ("raw", "clerk")
        },
        records=records,
    )


if __name__ == "__main__":
    main(run)
