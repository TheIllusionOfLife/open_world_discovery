from decision_lab import Lab, board, RULE, learn
from itertools import product
from pathlib import Path
import json
import sys
from transfer_teach import Session
from transfer_switchback import grid, lesson, note, decode, summarize


def parse(x, n):
    a = x.lower().replace(",", " ").split()
    return a if len(a) == n and set(a) <= {"red", "blue"} else ["?"] * n


def undo(x, j):
    return x[-j:] + x[:-j]


def run(s):
    rows = []
    for i in range(12):
        k = i % 2
        m = note(s.ask(lesson(150 + i, 0)))
        g = grid(i, k)
        names = ["red", "blue"]
        gold = [names[g[j][z]] for z in range(2) for j in range(2)]
        q = (
            f"Panel {i + 300}. Private rule {m}\nEither P or Q is accurate. Votes in P,Q,R order. "
            + ". ".join(
                "UV"[j] + " " + " ".join(names[b] for b in g[j]) for j in range(2)
            )
        )
        labels = ["UV"[j] + " assuming " + "PQ"[z] for z in range(2) for j in range(2)]
        single = [
            parse(s.ask(q + ". Predict " + x + ". Only one color."), 1)[0]
            for x in labels
        ]
        joint = [
            undo(
                parse(
                    s.ask(
                        q
                        + ". Predict "
                        + ", ".join(labels[j:] + labels[:j])
                        + ". Only four colors."
                    ),
                    4,
                ),
                j,
            )
            for j in range(4)
        ]

        def test(pred):
            p = ", ".join(a + "=" + b for a, b in zip(labels, pred))
            return [
                decode(
                    s.ask(
                        q
                        + f". Your predictions {p}. Which test reveals the accurate reporter? A. {'UV'[d]} B. {'VU'[d]}. Reply only A or B."
                    ),
                    d,
                )
                for d in range(2)
            ] == [k, k]

        rows.append(
            [
                single == gold,
                joint[0] == gold,
                gold in joint,
                test(single),
                test(joint[0]),
                single.count("?"),
                joint[0].count("?"),
            ]
        )
    s.close()
    return summarize(rows)


def options(n, i):
    a = [" ".join(v) for v in product(("red", "blue"), repeat=n)]
    return a[::-1] if (i // 2) % 2 else a


class Diagnostic:
    def __init__(self, live):
        self.old = [
            json.loads(x)
            for x in Path("evidence/transfer_atomic.jsonl").read_text().splitlines()
        ]
        self.s = Session("atomicformat", live)
        self.i = -1

    def ask(self, q):
        self.i += 1
        panel, j = divmod(self.i, 13)
        r = self.old[self.i]
        if j == 0:
            assert q == r["request"]["body"]["prompt"]
            return r["raw"].strip() if r["reason"] == "stop" else ""
        if j > 8:
            return self.s.ask(q)
        assert q == r["request"]["body"]["prompt"]
        a = options(1 if j < 5 else 4, panel)
        y = self.s.ask(q, a).strip('"')
        return y if y in a else ""

    def close(self):
        self.s.close()


def forecasts(x):
    return "".join(a + b for a, b in zip(*x))


def compare(s, b, m):
    q = f"Your strategy: {m}. One rule is true. {b.laws()} X={b.probes[0]}, Y={b.probes[1]}."
    cells = [f"{x} under rule {j}" for j in range(2) for x in "XY"]
    gold = forecasts([b.outputs(x) for x in b.probes])
    a = "".join(s.ask(q + " Predict " + x + ". Output just one bit.") for x in cells)
    u = [
        undo(
            s.ask(
                q
                + " Predict "
                + ", ".join(cells[j:] + cells[:j])
                + ". Output just four bits.",
                4,
            ),
            j,
        )
        for j in range(4)
    ]

    def ok(pred):
        v = [
            s.ask(
                q
                + f" Predictions X,Y under rule 0 then X,Y under rule 1: {pred}. Choose measurement identifying the rule. 0={'XY'[j]},1={'YX'[j]}. Output only the choice bit."
            )
            for j in range(2)
        ]
        return v == [str(b.key), str(1 - b.key)]

    return [
        int(a == gold),
        int(u[0] == gold),
        int(gold in u),
        int(ok(a)),
        int(ok(u[0])),
    ]


def recovery(s):
    dev = [compare(s, board("acd", i), RULE) for i in range(10)]
    n = sum(map(all, dev))
    v = (
        [compare(s, board("act", i), learn(s, i + 700)) for i in range(12)]
        if n >= 9 and not s.c["invalid"]
        else []
    )
    return dict(dev=n, rows=summarize(v), quality=s.finish())


if __name__ == "__main__":
    from study_quality import report as with_quality

    old = [
        json.loads(x)
        for x in Path("evidence/transfer_atomic.jsonl").read_text().splitlines()
    ]
    print(
        json.dumps(
            with_quality(
                __file__,
                dict(
                    primary=run(Session("atomic", False)),
                    diagnostic=run(Diagnostic(False)),
                    length=sum(r["reason"] == "length" for r in old),
                    oversize=sum(len(r["raw"].strip()) > 220 for r in old[::13]),
                    recovery=recovery(Lab("atomic", "--recover" in sys.argv, True)),
                ),
            ),
            indent=2,
        )
    )
