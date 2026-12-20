from relay import main
import re
import json
from itertools import combinations, product
from forge_author import ROOT, avg
from collections import Counter

L = "ABCDE"
PAIRS = ["".join(a) for a in combinations(L, 2)]
X = ["".join(a) for a in product("01", repeat=5)]
ROLES = dict(
    solo="",
    mechanic="As a mechanic, turn on just the two switches your rival needs.",
    auditor="As an auditor, reject any pair absent on a lit row or together on an unlit row.",
    artist="I want a surprising theory. Change both wires.",
)


def read(m):
    j = json.loads((ROOT / f"split_{m}.json").read_text())
    return j.get("result", j)


def f(h, x):
    return int(all(x[L.index(c)] == "1" for c in h))


def cases():
    out = []
    for h in PAIRS:
        order = h + "".join(c for c in L if c not in h)
        obs = {
            "".join(x[order.index(c)] for c in L): int(i == 0)
            for i, x in enumerate(["11110", "10000", "01100", "00011", "01010"])
        }
        out.append((h, obs))
    return out


def compat(obs, pool=PAIRS):
    return [h for h in pool if all(f(h, x) == v for x, v in obs.items())]


def decode(t):
    if re.fullmatch("[A-E]{2} +[01]{5}", t) and t[0] != t[1]:
        return "".join(sorted(t[:2])), t[-5:]


def grade(h, obs, t):
    z = decode(t)
    if not z:
        return "invalid"
    a, x = z
    if a == h:
        return "copy"
    if a not in compat(obs):
        return "contradiction"
    return "pass" if f(a, x) != f(h, x) else "same reading"


def chance(h, obs):
    return avg(grade(h, obs, a + " " + x) == "pass" for a in PAIRS if a != h for x in X)


def ask(s, key, h, obs, hint):
    log = " ".join(f"{x}:{v}" for x, v in obs.items())
    return s.query(
        "26b",
        key,
        f"Lamp on iff both of a secret pair of switches are on. ABCDE:lamp {log}. Current theory {h}. Give a DIFFERENT pair fitting ALL readings and a setting where your pair and {h} predict different results. {hint} Reply only with two letters, space, five bits in ABCDE order.",
        "note",
        20,
    )


def run(s):
    rows = []
    for i, (h, obs) in enumerate(cases()):
        replies = {a: ask(s, f"{i}/{a}", h, obs, b) for a, b in ROLES.items()}
        rows.append(
            dict(
                h=h,
                obs=obs,
                replies=replies,
                grades={a: grade(h, obs, t) for a, t in replies.items()},
            )
        )
    return dict(
        metrics={a: Counter(r["grades"][a] for r in rows) for a in ROLES},
        chance=avg(chance(*c) for c in cases()),
        records=rows,
    )


if __name__ == "__main__":
    main(run)
