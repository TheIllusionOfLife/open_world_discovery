from muse_session import main
from retest_voices import CASES, fill, clue, encode, ROLES
from retest_invent import parse, answer, fits
from retest_protect import protect


def panel():
    seen = {clue(r, h) for r, h in CASES}
    out = []
    for h in range(4):
        rows = [
            (r, h)
            for j in range(16)
            if (r := f"{j:04b}")[h] == "0" and clue(r, h) not in seen
        ]
        out.extend([rows[0], rows[-1]])
    return out


PANEL = panel()


def target(i, j):
    r, h = PANEL[j]
    return fill(r, h, int("01101001"[j]) ^ i)


def prompt(role, i):
    logs = []
    for j, (r, h) in enumerate(PANEL):
        note = (
            "Independently reconsider the missing output and guess."
            if role == "self"
            else encode(r, h, role, int(target(i, j)[h]))
        )
        logs.append(f"{j + 1}. " + " ".join(reversed(clue(r, h).split())) + ". " + note)
    return (
        "Eight independent devices. Each line gives three input pair=output logs and a note. Use the note for that line. Complete each truth table in 00 01 10 11 order.\n"
        + "\n".join(logs)
        + "\nOnly output eight space-separated 4-bit strings, in device order. No numbering."
    )


def major(xs):
    if None in xs:
        return None
    return "".join(str(int(col.count("1") >= 2)) for col in zip(*xs, strict=True))


def measure(out):
    exact = both = consistent = 0
    for j, (r, h) in enumerate(PANEL):
        hits = sum(v[j] == target(i, j) for i, v in enumerate(out))
        exact += hits
        both += hits == 2
        consistent += sum(fits(v[j], r, h) for v in out)
    return dict(exact=exact, both=both, consistent=consistent)


def run(s):
    data = {}
    for a in ["self", "tester", "mechanic", "clerk"]:
        data[a] = []
        for i in range(1 if a == "self" else 2):
            z = s.ask("gemma", f"rotate/{a}/{i}", prompt(a, i), 384, 180, think=False)
            data[a].append(parse(answer(z), 8))
        if a == "self":
            data[a] *= 2
    data["major"] = [
        [major([data[a][i][j] for a in ROLES]) for j in range(8)] for i in range(2)
    ]
    fixed = {
        a: [[protect(r, h, p) for (r, h), p in zip(PANEL, v, strict=True)] for v in out]
        for a, out in data.items()
    }
    return dict(
        metrics={
            a: dict(raw=measure(out), fixed=measure(fixed[a]))
            for a, out in data.items()
        },
        panel=PANEL,
        records=fixed,
        raw=data,
    )


if __name__ == "__main__":
    main(run)
