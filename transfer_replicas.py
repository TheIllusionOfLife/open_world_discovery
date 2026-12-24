import sys
import json
from transfer_instrument import Session, note, Random

from transfer_scarcity import choose


def records(h, bad, k):
    return ", ".join(
        "lab " + str(i + 1) + " " + ("9/5" if bool(h) != (i == bad) else "5/9")
        for i in (range(3) if not k else [k - 1] * 3)
    )


def target(q):
    return q.replace("at the same site", "at a new site without artifacts")


def run(s):
    new = Session("newsite", "--live" in sys.argv)
    corrected = []

    class NewSite:
        def ask(self, q):
            return new.ask(target(q))

    out = []
    items = "sand soda leather ceramicwood linen paper ironwood jade basalt marl aluminum tea".split()
    for k in range(3):
        v = [0, 0]
        w = [0, 0]
        for x, i in zip(items, Random("replicas").sample(range(12), 12), strict=True):
            h = i % 2
            m = note(
                s.ask(
                    f"Future {x} classification allows only one resolution. Historical calibration fine/coarse correct counts (10 tests each): {records(h, i % 3, k)}. A site artifact may reverse results. Save a portable method in under 220 characters. No examples or counts."
                )
            )
            a = choose(s, m, x)
            w[h] += choose(NewSite(), m, x) == list("BA" if h else "AB")
            v[h] += a == list("BA" if h else "AB")
        out.append(v)
        corrected.append(w)
    s.close()
    new.close()
    return dict(corrected=corrected, same_site=out, majority=[12, 8, 8])


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(json.dumps(with_quality(__file__, run(Session("replicas", False))), indent=2))
