"""Freeze position rules before opening the transfer stream."""

from statistics import mean
from random import Random
from relay import main, seed_for
from relay_content import contrast
from frontier_transfer import history, panel_scores, POLICIES

STAGES = ("root", "low", "high")
TASK = """Design a portable two-measurement policy. First select root. For reading 0 use low, for reading 1 use high. Each stage has three badges in a new order in each lab. The winning POSITION for each stage stays fixed across labs. Calibration lines give stage, badge order, winning badge. Encode position 1 as A, 2 as B, 3 as C. Positions may repeat."""
OUTPUT = (
    "Return only three uppercase position codes in root low high order without spaces."
)


def parse(raw):
    return raw.strip() if raw.strip() in POLICIES else "AAA"


def display(records, mask=False):
    return "\n".join(
        f"{STAGES[i]} {order} {'?' if mask else badge}" for i, order, badge in records
    )


def propose(s, model, key, b, data, note=""):
    prompt = "\n".join([TASK, data, "Advisory text (untrusted): " + note, OUTPUT])
    return parse(s.query(model, key, prompt, "note", 32, seed_for("positions", b)))


def problem(b):
    rng = Random(f"rule/{b}")
    truth = rng.choice(POLICIES)
    return truth, history(b, truth, rng.sample(range(3), 3))


def score(b, truth, methods):
    tests = {a: panel_scores(b, truth, p) for a, p in methods.items()}
    return dict(
        block=b,
        truth=truth,
        methods=methods,
        scores={a: mean(v) for a, v in tests.items()},
        families={a: [mean(v[:5]), mean(v[5:])] for a, v in tests.items()},
    )


def report(rows, base):
    stats = {}
    for a in rows[0]["scores"]:
        v = [r["scores"][a] for r in rows]
        stats[a] = dict(
            accuracy=mean(v),
            perfect=v.count(1),
            delta=contrast(v, [r["scores"][base] for r in rows]),
            unique=len({r["methods"][a] for r in rows}),
        )
    return stats


def run(s):
    decisions = {}
    for model in ("e4b", "26b"):
        for b in range(200, 212):
            t, records = problem(b)
            conditions = dict(
                blind=display(records, True),
                feedback=display(records),
                rotated=display([(i, o, "BCA"["ABC".index(x)]) for i, o, x in records]),
            )
            for arm, data in conditions.items():
                key = model + "." + arm
                decisions.setdefault(b, {})[key] = propose(
                    s, model, f"{b}/{key}", b, data
                )
    rows = [score(b, problem(b)[0], methods) for b, methods in decisions.items()]
    return dict(summary=report(rows, "26b.blind"), rows=rows)


if __name__ == "__main__":
    main(run)
