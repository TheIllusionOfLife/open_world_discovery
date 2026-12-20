from relay import main
from split_field import trial, data, DEV, avg, describe, result as result
from forge_author import parse, choices
from random import Random

DESC = [
    "D current vote disagreement",
    "C fraction of target predictions differing between possible new labels",
    "S like C on uniform binary grid",
    "T maximum fraction of target predictions changed from original by an update",
]
ROLES = dict(
    solo="",
    guard="I maintain the service. Protect successes by penalizing disruptive changes.",
    scout="I want new discoveries. Reward broad changes even away from current users.",
    user="As a user I care about informative changes on actual targets.",
)


def make(dataset, seed):
    d, src, _ = dataset
    r = trial(dataset, seed)
    base = [(src[j][0], src[j][1] > r["cut"]) for j in r["ids"][:8]]
    z = describe(base, [src[j][0] for j in r["ids"][8:]], range(1 << d), d)
    for x, u in zip(r["x"], z["x"], strict=True):
        x[2] = u[1]
    return r


def error(e, r):
    if parse(e) is None:
        return avg(r["loss"])
    return avg(r["loss"][j] for j in choices(e, r))


def distinct(es, rs):
    return len({tuple(tuple(choices(e, r)) for r in rs) for e in es if parse(e)})


def ask(s, key, i, note):
    z = DESC.copy()
    Random(f"ask/{i}").shuffle(z)
    return s.query(
        "26b",
        key,
        "Design a score to select one label to measure for lower classification error. Highest wins. Features in [0,1]: "
        + ", ".join(z)
        + ". "
        + note
        + " Return ONLY one arithmetic formula using DCST, digits 0-9, + - * and parentheses. No equals sign or explanation.",
        "note",
        32,
    )


def scores(es, rs):
    rows = sum(rs.values(), [])
    return dict(
        valid=sum(parse(e) is not None for e in es),
        distinct=distinct(es, rows),
        by={k: avg(error(e, r) for e in es for r in v) for k, v in rs.items()},
        loss=avg(error(e, r) for e in es for r in rows),
    )


def run(s):
    arms = {a: [ask(s, f"{a}/{i}", i, t) for i in range(6)] for a, t in ROLES.items()}
    rs = {k: [make(data(k, 3), f"split/{k}/3/{i}") for i in range(48)] for k in DEV}
    return dict(
        metrics={
            a: scores(es, rs) for a, es in (arms | {e: [e] for e in "DCST"}).items()
        },
        arms=arms,
        records=rs,
    )


if __name__ == "__main__":
    main(run)
