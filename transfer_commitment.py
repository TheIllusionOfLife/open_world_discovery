import json
import re
import sys
from random import Random
from transfer_teach import Session, write
from transfer_reform import learn, labs, summarize, FILTERS, message, report, interval
from transfer_routing import outcomes

ARMS = ("real", "shuffle", "alone")


def train(j, seed="commitment"):
    z = Random(f"{seed}/order/{j}").sample([0, 1] * 6, 12)
    return [
        (sum(y for _, y in message(c, FILTERS[r])), r)
        for (_, _, _, c, _), r in zip(labs(j, seed, "demo", 12), z)
    ]


def request(rows, j, k):
    return (
        write(rows, j, k).split(". Write a general")[0]
        + ". Choose a rule predicting protocol from successes. Hk means red if successes >= k, blue otherwise. Lk means red if successes <= k, blue otherwise. Integer k from 0 through 12. Output H or L followed by the number only."
    )


def decode(s):
    if re.fullmatch("[HL]([0-9]|1[012])", s):
        return (s[0], int(s[1:]))


def red(rule, x):
    if rule is None:
        return False
    op, k = rule
    return x >= k if op == "H" else x <= k


def erm(rows):
    return min(
        ((op, k) for op in "HL" for k in range(13)),
        key=lambda t: sum(red(t, x) != (y == 0) for x, y in rows),
    )


def score(j, policies, seed="commitment"):
    table = learn(j, seed, "selected")
    rows = []
    for q, a, b, c, y in labs(j, seed, "test", 128):
        for m in FILTERS:
            s = message(c, m)
            r = outcomes(q, a, b, s, table, m)
            x = sum(v for _, v in s)
            rows.append(
                r
                | {
                    k: r["correct"] if red(p, x) else r["naive"]
                    for k, p in policies.items()
                }
            )
    return summarize(rows)


def decode_json(s):
    try:
        v = json.loads(s)
    except ValueError:
        return None
    return decode(v) if isinstance(v, str) else None


def run(s, seed="commitment"):
    opts = (
        [op + str(k) for op in "HL" for k in range(13)]
        if seed.endswith("_enum")
        else None
    )
    parser = decode_json if opts else decode
    records = []
    for j in range(24):
        rows = train(j, seed)
        policies = {k: parser(s.ask(request(rows, j, k), opts)) for k in ARMS}
        records.append(
            dict(
                policies=policies,
                scores=score(j, dict(**policies, erm=erm(rows)), seed),
            )
        )
    s.close()
    v = [r["scores"] for r in records]
    return dict(
        accuracy=report(v),
        gap95=interval([r["real"] - r["alone"] for r in v]),
        invalid={k: sum(r["policies"][k] is None for r in records) for k in ARMS},
        records=records,
    )


if __name__ == "__main__":
    from study_quality import report as with_quality

    primary = run(Session("commitment", False))
    diag = "commitment_enum"
    diagnostic = run(Session(diag, "--diagnostic" in sys.argv), diag)
    print(
        json.dumps(
            with_quality(__file__, dict(primary=primary, diagnostic=diagnostic)),
            indent=2,
        )
    )
