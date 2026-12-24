import json
import sys
from statistics import mean
from transfer_commitment import (
    Session,
    train,
    request,
    decode_json,
    erm,
    score,
    red as red,
    report,
)


def inverse(p):
    if p is None:
        return None
    op, k = p
    if op == "H":
        return ("L", k - 1) if k else ("H", 13)
    return ("H", k + 1)


def ok(a, b):
    return bool(a and b and a[0] == "H" and a[1] > 0 and b[0] == "L" and b[1] < 12)


def policy(s, rows, j, order):
    prompt = request(rows, j, "real")
    high = "Hk means red if successes >= k, blue otherwise."
    low = "Lk means red if successes <= k, blue otherwise."
    if order == "LH":
        prompt = prompt.replace(high + " " + low, low + " " + high).replace(
            "H or L", "L or H"
        )
    return decode_json(s.ask(prompt, [o + str(k) for o in order for k in range(13)]))


def run(s):
    stats = []
    for j in range(16):
        a = train(j, "convention")
        b = [(x, 1 - y) for x, y in a]
        rules = {"erm": inverse(erm(b))}
        hits = []
        for order in ("HL", "LH"):
            p, q = [policy(s, x, j, order) for x in (a, b)]
            hits.append(ok(p, q))
            rules.update(
                {
                    order + "adapt": inverse(q),
                    order + "blind": inverse(p),
                    order + "original": p,
                }
            )
        z = score(j, rules, "convention")
        stats.append(
            dict(
                both=all(hits),
                **{
                    k: mean(z[o + k] for o in ("HL", "LH"))
                    for k in ("adapt", "blind", "original")
                },
                erm=z["erm"],
                solo=z["solo"],
            )
        )
    s.close()
    return dict(calls=s.i, percent=report(stats), histories=stats)


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("convention", "--live" in sys.argv))),
            indent=2,
        )
    )
