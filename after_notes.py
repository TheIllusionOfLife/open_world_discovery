import re
from after_questions import load, assign, QUESTIONS
from after_practice import prompt
from after_calibrate import query, valid
from muse_session import main


def clean(text):
    s = " ".join(text.split())
    if (
        len(s) > 240
        or re.search(r"\b[PQRS]+\b|\d{2,}", s)
        or any(q.lower() in s.lower() for q in QUESTIONS)
    ):
        return ""
    return s


def write(i, k):
    r = load("practice")[i]
    q = QUESTIONS[assign()[i][k]]
    return f"""Write one reusable strategy in at most 25 English words (240 characters). No examples, letters naming tests, numbers or answers. Do not solve the old task again. Only output the strategy.
Your past task:
{prompt(i)}
Your plan: {r["plan"] or "no response within budget"}. Accuracy {r["actual"]:.0%}. Best possible {r["best"]:.0%}.
Reflection question: {q}
Only a general strategy for a different task:"""


def collect(s, items):
    cache = {}
    for key, p in items:
        if p not in cache:
            r = query(s, "muse", key, p)
            cache[p] = r["raw"] if valid(r) else ""
        yield cache[p]


def run(s):
    items = [(f"memo/{i}/{k}", write(i, k)) for i in range(12) for k in "ABC"]
    answers = collect(s, items)
    rows = [{k: clean(next(answers)) for k in "ABC"} for i in range(12)]
    return dict(
        nonempty={k: sum(bool(r[k]) for r in rows) for k in "ABC"},
        different=sum(r["B"] != r["C"] for r in rows),
        rows=rows,
    )


if __name__ == "__main__":
    main(run, study="after_notes")
