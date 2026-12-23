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


if __name__ == "__main__":
    print(json.dumps(run(Session("switchback", "--live" in sys.argv)), indent=2))
