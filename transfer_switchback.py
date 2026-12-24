from decision_lab import codes as codes
from pathlib import Path
from decision_lab import Lab, board, RULE
import json
import sys
from transfer_teach import Session
from transfer_forecast import decode, lesson, note, summarize, Random


def grid(i, k):
    b = (i // 2) % 2
    return [[b, b ^ int(j == k), (i // 4 + j) % 2] for j in range(2)]


def run(s):
    arms = []
    for mode in (0, 1):
        rows = []
        for i in range(12):
            m = note(s.ask(lesson(70 + i, mode)))
            ids = [f"T{i + 20}{x}" for x in "pqr"]
            picks = []
            for k in range(2):

                def show(j):
                    return (
                        "UV"[j]
                        + " "
                        + ", ".join(
                            ids[z] + "=" + ["red", "blue"][grid(i, k)[j][z]]
                            for z in Random(f"sb{i}").sample(range(3), 3)
                        )
                    )

                q = f"Your note: {m}\nOne of {ids[0]} and {ids[1]} always predicts correctly. Compare tests: {show(i % 2)}. {show(1 - i % 2)}."
                pred = s.ask(
                    q
                    + f" Predict U,V if {ids[0]} reliable, then U,V if {ids[1]} reliable. Only four colors."
                )
                for d in range(2):
                    picks.append(
                        decode(
                            s.ask(
                                q
                                + f" Your estimates: {pred}. Which test identifies the reliable station? A. {'UV'[d]} B. {'VU'[d]}. Reply only A or B."
                            ),
                            d,
                        )
                    )
            rows.append(
                [int(picks == v) for v in [[0, 0, 1, 1], [0] * 4, [1] * 4]]
                + [picks.count(None)]
            )
        arms.append(summarize(rows))
    s.close()
    return arms


def missing():
    a = [
        json.loads(x)
        for x in Path("evidence/transfer_switchback.jsonl").read_text().splitlines()
    ]
    z = [
        (
            int("Your estimates: ." in x["request"]["body"]["prompt"]),
            decode(x["raw"].strip(), (i % 7 - 2) % 3) == (i % 7 // 4),
        )
        for i, x in enumerate(a)
        if i % 7 in (2, 3, 5, 6)
    ]
    return dict(
        truncated=sum(x["reason"] == "length" for x in a),
        notes=sum(len(x["raw"].strip()) > 220 for x in a[::7]),
        blank=sum(b for b, c in z),
        hit_blank=sum(b * c for b, c in z),
        hit_present=sum((1 - b) * c for b, c in z),
    )


def make(i, seed="sw"):
    b = board(seed, i)
    j = b.wires[1]
    x = b.probes[0]
    b.probes[1] = x[:j] + str(1 - int(x[j])) + x[j + 1 :]
    b.key = int(b.outputs(x)[0] == b.outputs(x)[1])
    return b


def study(s, b, m):
    hits = []
    exact = 0
    for j in (0, 1):
        x, y = b.probes[:: 1 - 2 * j]
        q = f"Private rule: {m}. One law is true. {b.laws()} X={x}, Y={y}."
        pred = s.ask(
            q + " Predict X,Y under rule 0 then X,Y under rule 1. Only four bits.", 4
        )
        exact += pred == "".join(a + c for a, c in zip(b.outputs(x), b.outputs(y)))
        for z in (0, 1):
            p = s.ask(
                q
                + f" Your four predictions {pred}. Which measurement identifies the rule? 0={'XY'[z]} 1={'YX'[z]}. Only one choice bit."
            )
            hits.append(p == str(b.key ^ z ^ j))
    return [int(all(hits)), exact]


def practice(s, i, peer):
    b = board("private" + str(i), i)
    q = f"Practice: {b.laws()} 0={b.probes[0]}, 1={b.probes[1]}. Which measurement distinguishes them? Only the index bit."
    a = s.ask(q)
    x = b.probes[int(a or 0)]
    comment = (
        f"Peer rates that choice as {'diagnostic' if a == str(b.key) else 'uninformative'}."
        if peer
        else "Judge the choice yourself."
    )
    return s.ask(
        q
        + f" You chose {x}, observed {b.outputs(x)[b.hidden]}. {comment} Only write a general strategy in 20 words for a new task, no examples.",
        0,
    )


def corrected(s):
    dev = [study(s, make(i, "devsw"), RULE) for i in range(10)]
    n = dev.count([1, 2])
    return dict(
        dev=n,
        arms=[
            summarize([study(s, make(i), practice(s, i, p)) for i in range(12)])
            for p in (True, False)
        ]
        if n >= 9
        else [],
        quality=s.finish(),
    )


def closed(s):
    scores = []
    for i in range(10):
        practice(s, i + 100, i % 2)
        scores.append(study(s, make(i, "verify"), RULE))
    dev = scores.count([1, 2])
    arms = []
    if dev >= 9 and not s.c["invalid"]:
        for p in [True, False]:
            v = []
            for i in range(12):
                m = practice(s, i + 200, p)
                if s.c["invalid"]:
                    break
                v.append(study(s, make(i, "retest"), m))
            arms.append(summarize(v))
    return dict(dev=dev, arms=arms, quality=s.finish())


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(
                __file__,
                dict(
                    original=run(Session("switchback", False)),
                    missing=missing(),
                    corrected=corrected(Lab("switchback", False)),
                    replication=closed(Lab("retest361", "--retest" in sys.argv, True)),
                ),
            ),
            indent=2,
        )
    )
