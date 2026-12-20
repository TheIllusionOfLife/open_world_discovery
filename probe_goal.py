from collections import Counter
from probe_design import ABC, BALANCE, lab, bits, risk, avg
from relay import main

CUSTOMER = "I buy the final product. Choose the measurement whose pattern tracks the target, even if you must invert the bits."


def parse(x):
    x = x.strip()
    return x if x in tuple(ABC) else None


def values(w, c):
    return [risk([c], [v]) for v in w["tests"]]


def case(i):
    for k in range(100):
        w = lab(i, f"goal-{k}")
        for c in w["future"]:
            v = values(w, c)
            if v.count(min(v)) == 1 and (sum(w["tests"][v.index(min(v))]) == 3) == (
                i < 6
            ):
                return w, c
    raise ValueError(i)


def choose(s, key, rows, note, goal, labels=ABC):
    table = "\n".join(f"{a} {bits(r)}" for a, r in zip(labels, rows, strict=True))
    msg = f"""Six possible laws, equally likely, one digit per law. Buy ONE measurement A, B or C.
{table}
{goal}
{note}
Reply with just the measurement letter."""
    return parse(s.query("26b", key, msg, "note", 8))


def run(s):
    out = {}
    records = []
    for arm, note in dict(solo="", balance=BALANCE, customer=CUSTOMER).items():
        losses = []
        labels = []
        positions = []
        same = 0
        for i in range(12):
            w, c = case(i)
            v = values(w, c)
            picks = []
            ds = []
            for k in (0, 1):
                order = [(j + i + k) % 3 for j in range(3)]
                tag = ABC[2 * k :] + ABC[: 2 * k]
                ans = choose(
                    s,
                    f"{arm}/{i}/{k}",
                    [w["tests"][j] for j in order],
                    note,
                    "Predict the hidden target with least squared error. Target predictions: "
                    + bits(c),
                    tag,
                )
                pos = tag.index(ans) if ans else None
                idx = order[pos] if ans else None
                picks.append(idx)
                labels.append(ans or "-")
                positions.append(str(pos))
                ds.append(v[idx] if ans else risk([c], []))
            same += picks[0] is not None and picks[0] == picks[1]
            records.append(dict(i=i, arm=arm, picks=picks, risks=v))
            losses.append(avg(ds))
        out[arm] = dict(
            agree=avg(losses[:6]),
            conflict=avg(losses[6:]),
            same=same,
            letters=dict(Counter(labels)),
            positions=dict(Counter(positions)),
        )
    for a, f in [("uniform", avg), ("best", min)]:
        vs = [f(values(*case(i))) for i in range(12)]
        out[a] = dict(agree=avg(vs[:6]), conflict=avg(vs[6:]))
    return dict(metrics=out, records=records)


if __name__ == "__main__":
    main(run)
