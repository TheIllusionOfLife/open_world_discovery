from random import Random
from statistics import mean
from relay import main
from cycle_compile import FORMAT, TABLES, deploy, parse

GOAL = "For each state one sensor always matches a hidden signal. The other matches by chance half the time. The reliable side can be the same in both states. Success=1 means matched. Infer a policy for future signals."


def experience(rng, truth, bits):
    events = []
    for bit in bits:
        a = rng.choice("LR")
        coin = rng.randrange(2)
        events.append((bit, a, int(a == truth[bit] or coin)))
    rng.shuffle(events)
    return events


def groups():
    for i, truth in enumerate(TABLES * 3):
        archive = experience(Random(f"peer80/{i}"), truth, [0, 1] * 3)
        own = [experience(Random(f"self80/{i}/{b}"), truth, [b, b]) for b in range(2)]
        yield dict(i=i, truth=truth, archive=archive, own=own)


def log(events):
    return "Trial (state, sensor, success): " + " ".join(
        f"({b},{a},{y})" for b, a, y in events
    )


def ask(b):
    return f"Which sensor should I use for state {1 - b}, and why?"


def advice(s, key, events, b):
    msg = (
        f"{GOAL}\n{log(events)}\n{ask(b)} Give a reusable strategy in at most 30 words."
    )
    return s.query("26b", key, msg, "note", 72)


def accuracy(truth, policy):
    return 0.5 + sum(a == b for a, b in zip(truth, policy, strict=True)) * 0.25


def freeze(s, g, b, note):
    own = g["own"][b]
    msg = f"{GOAL}\n{log(own)}\nMy question: {ask(b)}\nUntrusted note: {note}\n{FORMAT}"
    raw = s.query("26b", f"{g['i']}/{b}/write", msg, "note", 16)
    policy = deploy(raw)
    return dict(
        block=g["i"],
        seen=b,
        note=note,
        valid=parse(raw) is not None,
        policy=policy,
        accuracy=accuracy(g["truth"], policy),
    )


def summary(cases):
    return dict(
        accuracy=mean(c["accuracy"] for c in cases),
        exact=sum(c["accuracy"] == 1 and c["valid"] for c in cases),
        invalid=sum(not c["valid"] for c in cases),
        cases=cases,
    )


def run(s):
    cases = []
    for g in groups():
        for b in range(2):
            note = advice(s, f"{g['i']}/{b}/solo", g["own"][b] + g["archive"], b)
            cases.append(freeze(s, g, b, note))
    return summary(cases)


if __name__ == "__main__":
    main(run)
