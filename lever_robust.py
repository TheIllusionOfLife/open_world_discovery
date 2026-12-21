import json
from lever_adviser import NAMES, NOTES, prompt, pick, answer
from lever_field import parts, menu, fit, predict, avg, evaluate
from lever_branch import ROOT
from functools import cache


def rates(y, pred):
    if len(set(y)) < 2:
        raise ValueError("missing class")
    wrong = [int(a != b) for a, b in zip(y, pred, strict=True)]
    return avg(wrong), avg(avg(a for a, b in zip(wrong, y) if b == c) for c in [0, 1])


@cache
def saved():
    out = {}
    for r in map(json.loads, (ROOT / "lever_adviser.jsonl").read_text().splitlines()):
        _, k, a, j = r["key"].split("/")
        order = prompt(k, int(j), int(a))[1]
        out[r["key"]] = pick("".join(answer(r).split()), order)
    return out


@cache
def stats(k, ids):
    train, *groups = parts(k)
    table = fit(train, ids) if isinstance(ids, tuple) else None
    fee = 0.02 * (len(ids) - 1) if table else 0
    data = []
    for rows in groups:
        v = rates(
            [y for x, y in rows],
            [predict(x, table, ids) if table else ids for x, y in rows],
        )
        data.append([x + fee for x in v])
    return data


def panel(k):
    uniform = [r["ids"] for r in menu(k, 3)]

    def mix(choices):
        rs = []
        for ids in choices:
            group = uniform if ids is None else [ids]
            rs.append(
                [
                    [avg(stats(k, v)[i][j] for v in group) for j in range(2)]
                    for i in range(3)
                ]
            )
        a, b = [[avg(r[i][j] for r in rs) for i in range(3)] for j in [0, 1]]
        return dict(
            mean=avg(a),
            balanced=avg(b),
            omit=[avg(a[:i] + a[i + 1 :]) for i in range(3)],
            groups=a,
            balanced_groups=b,
        )

    groups = dict(
        random=uniform,
        zero=[0],
        one=[1],
        single=[evaluate(k, 1)["best"]["ids"]],
        triple=[evaluate(k, 3)["best"]["ids"]],
    )
    for a in range(3):
        groups[f"arm{a}"] = [
            saved()[f"adviser/{k}/{a}/{j}"] for j in range(len(NAMES[k]))
        ]
        if a:
            groups[f"direct{a}"] = [NOTES[k][a - 1][1]]
    return {a: mix(v) for a, v in groups.items()}


def run():
    return dict(
        metrics={k: panel(k) for k in NAMES},
        counts={
            k: [[sum(y == v for x, y in rows) for v in [0, 1]] for rows in parts(k)[1:]]
            for k in NAMES
        },
        records=saved(),
    )


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
