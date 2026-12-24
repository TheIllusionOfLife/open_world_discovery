from after_questions import load
from after_notes import collect
from after_polarity import case, page
from after_worlds import plans, score
from muse_session import main
from statistics import mean

SPLIT = "held298"
KEYS = "ABC"


def text(i, j, k):
    note = load("notes")["rows"][i][k]
    return f"""Your saved strategy: {note}
One hidden machine is drawn proportionally to weight. Read two different tests to maximize expected target prediction accuracy. After the first result you may choose the next test. A predictor will use weighted majority among matching rows.
{page(SPLIT, i, j)}
Which test FIRST? Give your best choice within budget. Output one letter only: A, B or C."""


def action(raw, exclude=None):
    s = raw.strip()
    if len(s) == 1 and s in KEYS and KEYS.index(s) != exclude:
        return KEYS.index(s)


def describe(i, j, a):
    rows, t, _ = case(SPLIT, i, j)
    ceiling = max(
        (score(rows, p) for p in plans() if p[0] == a), default=score(rows, (None,) * 3)
    )
    return dict(first=a, optimal=a == t[0], valid=a is not None, ceiling=ceiling)


def indices():
    return [(i, j, k) for i in range(12) for j in range(2) for k in "ABC"]


def run(s):
    items = [(f"first/{i}/{j}/{k}", text(i, j, k)) for i, j, k in indices()]
    records = [
        dict(i=i, j=j, k=k, **describe(i, j, action(raw)))
        for (i, j, k), raw in zip(indices(), collect(s, items), strict=True)
    ]
    summary = {
        k: {
            v: mean(x[v] for x in records if x["k"] == k)
            for v in ("valid", "optimal", "ceiling")
        }
        for k in "ABC"
    }
    return dict(summary=summary, records=records)


if __name__ == "__main__":
    main(run, study="after_first")
