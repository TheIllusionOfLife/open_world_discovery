from muse_session import main
from random import Random
from lever_advice import PAIRS, RULES, IDS, NOTES, log, answer, compare

KEYS = sum(PAIRS, [])
DESCRIPTIONS = {
    "E": "two-wire comparison (agreement or disagreement)",
    "Q": "majority of three votes with possible inversions",
}


def compile_rule(k, kind):
    if kind is None:
        return None
    (t,) = [t for a, t in RULES.items() if a[0] == kind and log(a, IDS) == log(k, IDS)]
    return t


def decode(raw, options):
    return options.get(raw.strip())


def family(k, flip):
    m = dict(zip("MN", "QE" if flip else "EQ"))
    text = "\n".join(f"{a} = {DESCRIPTIONS[b]}" for a, b in m.items())
    return (
        f"Records ABC=alarm: {log(k, IDS)}. {NOTES[k[0]]}\nWhich sensor mechanism is described?\n{text}\nAnswer M or N only.",
        m,
    )


def describe(k):
    if k[0] == "E":
        pair = "".join(a for a, b in zip("ABC", f"{int(k[1]):03b}") if b == "1")
        return pair + (" differ" if k[-1] == "+" else " agree")
    x = f"{int(k[1]):03b}"
    return "majority of " + " ".join(
        ("not-" if b == "1" else "") + a for a, b in zip("ABC", x)
    )


def wires(k):
    options = [a for a in RULES if a[0] == k[0]]
    Random(log(k, IDS)).shuffle(options)
    m = dict(zip("MNOPQRST", options))
    text = "\n".join(f"{a} = {describe(b)}" for a, b in m.items())
    return (
        f"Records ABC=alarm: {log(k, IDS)}. {NOTES[k[0]]}\nWhich wiring matches every record?\n{text}\nOutput only its letter.",
        m,
    )


def call(s, key, task):
    prompt, m = task
    z = s.ask("gemma", key, prompt, 128, 90, think=False)
    return decode(answer(z), m)


def run(s):
    rows = {}
    for k in KEYS:
        a, b = [call(s, f"compile/{k}/{i}", family(k, i)) for i in (0, 1)]
        v = call(s, f"wire/{k}", wires(k))
        rows[k] = dict(
            normal=compile_rule(k, a),
            reverse=compile_rule(k, b),
            wires=RULES.get(v),
            direct=compile_rule(k, k[0]),
        )
    return dict(
        metrics=compare(rows),
        stable=sum(v["normal"] == v["reverse"] == RULES[k] for k, v in rows.items()),
        records=rows,
    )


if __name__ == "__main__":
    main(run)
