from relay import main
import ast
from functools import cache
import json
from operator import add, sub, mul
from random import Random
import re
from dissent_field import DEV, draw, errors, avg, ROOT

VARS = "DCST"
DESC = [
    "distance from known points",
    "reduction in average distance to target cases",
    "spread of nearby labels",
    "fraction of targets whose neighbors change",
]
ROLES = dict(
    solo="",
    client="I represent the target users. Close gaps in coverage.",
    scout="I hunt anomalies. Look for rare inputs with conflicting nearby labels.",
    service="As a technician, I favor changes reaching many predictions, but avoid disruption in noisy regions.",
)


def read(name):
    v = json.loads((ROOT / f"forge_{name}.json").read_text())
    return v.get("result", v)


@cache
def parse(expr):
    if not re.fullmatch(r"[DCST0-9+*() -]{1,60}", expr) or re.search(r"\d\d", expr):
        return None
    try:
        node = ast.parse(expr.strip(), mode="eval").body
    except (SyntaxError, ValueError):
        return None
    if sum(1 for _ in ast.walk(node)) > 42:
        return None

    def build(x):
        if isinstance(x, ast.Name) and x.id in tuple(VARS):
            return lambda v: v[VARS.index(x.id)]
        if isinstance(x, ast.Constant) and type(x.value) is int:
            return lambda v: x.value
        if isinstance(x, ast.UnaryOp) and isinstance(x.op, ast.USub):
            f = build(x.operand)
            return lambda v: -f(v)
        if isinstance(x, ast.BinOp) and type(x.op) in (ast.Add, ast.Sub, ast.Mult):
            op = {ast.Add: add, ast.Sub: sub, ast.Mult: mul}[type(x.op)]
            a, b = build(x.left), build(x.right)
            return lambda v: op(a(v), b(v))
        raise ValueError

    try:
        return build(node)
    except ValueError:
        return None


def score(expr, x):
    f = parse(expr)
    return round(f(x), 9) if f else None


def choices(expr, t):
    vs = [score(expr, x) for x in t["x"]]
    if vs[0] is None:
        return [0, 1, 2]
    return [i for i, v in enumerate(vs) if v == max(vs)]


def loss(expr, t):
    return avg(t["e"][j] for j in choices(expr, t))


def scale(opts):
    hi = list(map(max, zip(*opts)))
    return [
        [round(x / (a or 1), 6) for x, a in zip(row, hi, strict=True)] for row in opts
    ]


def build(p):
    rs = []
    for k in DEV:
        for i in range(32):
            t = draw(k, p, 9000 + i)
            rs.append(dict(k=k, p=p, i=i, x=scale(t["options"]), e=errors(t)["3"]))
    return rs


def value(e, rs):
    return avg(loss(e, t) for t in rs)


def ask(s, key, i, n):
    desc = [a + "=" + v for a, v in zip(VARS, DESC, strict=True)]
    Random(f"author/{i}").shuffle(desc)
    msg = (
        "Return a single arithmetic expression, no explanation, no equals sign. Design a score to choose 3 new measurements from batches. Highest score wins. Goal: reduce nearest-neighbor error. Features scaled by column maximum: "
        + ", ".join(desc)
        + ". Use DCST variables, single digits, + - * and parentheses only. "
        + n
        + " Output only the formula."
    )
    return s.query("26b", key, msg, "note", 30)


def run(s):
    arms = {a: [ask(s, f"{i}/{a}", i, n) for i in range(8)] for a, n in ROLES.items()}
    train = build(1) + build(2)
    test = build(3)
    return dict(
        metrics={
            a: dict(
                error=avg(value(e, test) for e in es),
                by={
                    k: avg(value(e, [t for t in test if t["k"] == k]) for e in es)
                    for k in DEV
                },
                valid=sum(parse(e) is not None for e in es),
                unique=len(set(es)),
            )
            for a, es in arms.items()
        },
        baseline=dict(
            cover=value("C", test),
            uniform=value("", test),
            best=avg(min(t["e"]) for t in test),
        ),
        arms=arms,
        train=train,
        test=test,
    )


if __name__ == "__main__":
    main(run)
