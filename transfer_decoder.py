import json
import sys
from decision_lab import Lab
from transfer_switchback import practice, summarize
from decision_lab import board


def hit(p, k):
    if len(p) != 4:
        return 0
    a = [p[i] != p[i + 2] for i in range(2)]
    return 0.5 if a[0] == a[1] else int(a[k])


def trial(s, b, m):
    x, y = b.probes
    q = f"Private rule: {m}. One law is true. {b.laws()} X={x}, Y={y}."
    pred = s.ask(
        q + " Predict X,Y under rule 0 then X,Y under rule 1. Only four bits.", 4
    )
    v = [
        s.ask(
            q
            + f" Your four predictions {pred}. Which measurement identifies the rule? 0={'XY'[z]} 1={'YX'[z]}. Only one choice bit."
        )
        for z in range(2)
    ]
    a = hit(pred, b.key)
    return [
        a,
        int(v == [str(b.key), str(1 - b.key)]),
        hit(pred[:2] + pred[2:][::-1], b.key),
        int(v[0] == str(b.key)),
        0.5 + 0.5 * a,
    ]


def run(s):
    return [
        summarize(
            [trial(s, board("decode", i), practice(s, i + 500, p)) for i in range(24)]
        )
        for p in (True, False)
    ]


if __name__ == "__main__":
    from study_quality import report as with_quality

    s = Lab("decoder", "--live" in sys.argv, True)
    print(
        json.dumps(
            with_quality(__file__, dict(result=run(s), quality=s.finish())), indent=2
        )
    )
