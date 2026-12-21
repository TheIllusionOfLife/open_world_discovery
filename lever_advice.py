from muse_session import main
from lever_twins import RULES, log, choose, means
from lever_execute import parse, answer

IDS, PAIRS = choose()
NOTES = {
    "self": "Reconsider the examples yourself. Infer a simple consistent relationship and extend it to new inputs.",
    "E": "Mechanic: in past repairs only two wires mattered. Flipping both together preserved the alarm, but flipping just one reversed it.",
    "Q": "Inspection chief: all three wires voted. Some wires had reversed polarity. The side with at least two votes won.",
}


def prompt(k, role, notes=NOTES):
    return f"Design a one-bit alarm for three input bits A B C. Records (ABC=alarm): {log(k, IDS)}. {notes[role]} Give the complete output table in binary input order 000 001 010 011 100 101 110 111. Only eight joined bits. No explanation."


def assignments():
    return [(a, role) for a, b in PAIRS for role in NOTES]


def measure(k, p):
    t = RULES[k]
    return dict(
        valid=p is not None,
        consistent=bool(p and all(p[j] == t[j] for j in IDS)),
        exact=t == p,
        unseen=sum(t[j] != p[j] for j in range(8) if j not in IDS) / 5 if p else 1,
    )


def compare(rows):
    return {
        part: {
            a: means(
                [measure(k, v[a]) for k, v in rows.items() if k.startswith(prefix)]
            )
            for a in next(iter(rows.values()))
        }
        for part, prefix in [("all", ""), ("edge", "E"), ("vote", "Q")]
    }


def run(s):
    rows = {}
    for a, b in PAIRS:
        out = {}
        for role in NOTES:
            z = s.ask(
                "gemma", f"advice/{a}/{role}", prompt(a, role), 128, 90, think=False
            )
            out[role] = parse(answer(z), 1)[0]
        for k, rival in [(a, b), (b, a)]:
            rows[k] = dict(self=out["self"], field=out[k[0]], replay=out[rival[0]])
    return dict(metrics=compare(rows), records=rows)


if __name__ == "__main__":
    main(run)
