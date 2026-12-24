import sys
import json
from transfer_design import exam, correct, note, Session
from pathlib import Path


def history():
    rows = [
        json.loads(x)
        for x in Path("evidence/transfer_design.jsonl").read_text().splitlines()
    ]
    return [
        note(x["raw"].strip()) if x["reason"] == "stop" else "" for x in rows[24:48:3]
    ]


def edit(rule, k):
    data = [
        "lottery 0, time switch 12",
        "measurements withheld",
        "lottery 12, time switch 0",
    ][k]
    return f"Your current rule: {rule}\nA local placebo compared IDENTICAL recipes under production drift. Apparent differences: {data}. Reconsider your method. Save your final general advice in under 220 characters, no examples."


def run(s):
    out = {}
    for k in range(3):
        hits = []
        for item, rule in zip(
            "felt resin velvet leather satin canvas marble gauze".split(),
            history(),
            strict=True,
        ):
            new = note(s.ask(edit(rule, k)))
            ok = [correct(s.ask(exam(new, item, j)), j) for j in range(2)]
            hits.append([int(bool(new)), int(all(ok))])
        out[k] = [sum(v) for v in zip(*hits)]
    s.close()
    return out


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("revision", "--live" in sys.argv))),
            indent=2,
        )
    )
