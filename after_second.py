from statistics import mean
from after_questions import load
from after_first import KEYS, text, action, SPLIT, case
from after_notes import collect
from after_worlds import score
from muse_session import main


def measure(rows, a, moves):
    p, b, c = moves
    return dict(
        true=score(rows, (a, b, c)),
        swap=score(rows, (a, c, b)),
        pre=score(rows, (a, p, p)),
        one=score(rows, (a, None, None)),
        switch=b is not None and c is not None and b != c,
    )


def follow(i, j, k, a, state):
    common = text(i, j, k).split("Which test FIRST?")[0] + f"First chosen: {KEYS[a]}. "
    info = (
        "Choose in advance without seeing its result."
        if state is None
        else f"Observed result: {state}."
    )
    return (
        common
        + info
        + " Which different test next? Output one letter only: "
        + " or ".join(x for x in KEYS if x != KEYS[a])
        + "."
    )


def run(s):
    records = load("first")["records"]
    items = []
    for x in records:
        if x["valid"]:
            i, j, k, a = (x[key] for key in ("i", "j", "k", "first"))
            for z in (None, 0, 1):
                items.append((f"second/{i}/{j}/{k}/{z}", follow(i, j, k, a, z)))
    replies = collect(s, items)
    for x in records:
        a = x["first"]
        moves = (
            [action(next(replies), a) for _ in range(3)] if x["valid"] else [None] * 3
        )
        rows = case(SPLIT, x["i"], x["j"])[0]
        x.update(moves=moves, **measure(rows, a, moves))
    summary = {
        k: {
            v: mean(x[v] for x in records if x["k"] == k)
            for v in ("one", "true", "pre", "swap", "switch")
        }
        for k in KEYS
    }
    return dict(summary=summary, records=records)


if __name__ == "__main__":
    main(run, study="after_second")
