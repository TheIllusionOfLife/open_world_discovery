from muse_session import main
from retest_voices import CASES, fill, clue, ROLES, encode
from retest_invent import fits, parse, answer


def bits(i):
    return [int(r[h]) ^ i for r, h in CASES]


def prompt(role, i):
    logs = []
    for j, ((r, h), b) in enumerate(zip(CASES, bits(i))):
        extra = (
            "Independently reconsider the missing output and guess."
            if role == "self"
            else encode(r, h, role, b)
        )
        logs.append(f"{j + 1}. {clue(r, h)}. {extra}")
    return (
        "Eight independent devices. Each line gives three input pair=output logs and a note. Use the note for that line. Complete each truth table in 00 01 10 11 order.\n"
        + "\n".join(logs)
        + "\nOnly output eight space-separated 4-bit strings, in device order. No numbering."
    )


def score(out):
    exact = inverse = consistent = both = 0
    for j, (r, h) in enumerate(CASES):
        wins = 0
        for i, v in enumerate(out):
            p = v[j]
            wins += p == fill(r, h, bits(i)[j])
            inverse += p == fill(r, h, 1 - bits(i)[j])
            consistent += fits(p, r, h)
        both += wins == 2
        exact += wins
    return dict(exact=exact, inverse=inverse, consistent=consistent, both=both)


def run(s):
    data = {}
    for a in ["self", *ROLES]:
        data[a] = []
        for i in range(1 if a == "self" else 2):
            z = s.ask("gemma", f"roles/{a}/{i}", prompt(a, i), 384, 180, think=False)
            data[a].append(parse(answer(z), 8))
        if a == "self":
            data[a] *= 2
    return dict(metrics={a: score(out) for a, out in data.items()}, records=data)


if __name__ == "__main__":
    main(run)
