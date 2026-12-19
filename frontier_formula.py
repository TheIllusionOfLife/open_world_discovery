"""Compile untrusted proposals into a tiny arithmetic language without evaluation of code."""

import ast
import operator
from fractions import Fraction
from functools import lru_cache
from statistics import mean
from frontier_cut import notes
from frontier_laws import lab, values
from frontier_questions import TASK
from relay import main
from relay_content import contrast


@lru_cache(maxsize=4096)
def term(src, x, y):
    if len(src) > 120:
        raise ValueError("long")

    def parse(n):
        if type(n) is ast.Name and n.id in ("x", "y"):
            return Fraction(x if n.id == "x" else y)
        if type(n) is ast.Constant and type(n.value) is int and 0 <= n.value <= 24:
            return Fraction(n.value)
        ops = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
        }
        if type(n) is ast.BinOp and type(n.op) in ops:
            return ops[type(n.op)](parse(n.left), parse(n.right))
        if (
            type(n) is ast.Call
            and type(n.func) is ast.Name
            and n.func.id in ("min", "max")
            and len(n.args) == 2
            and not n.keywords
        ):
            return (max if n.func.id == "max" else min)(*map(parse, n.args))
        raise ValueError("unknown syntax")

    try:
        return parse(ast.parse(src, mode="eval").body)
    except (SyntaxError, ArithmeticError) as exc:
        raise ValueError("invalid formula") from exc


def freeze(src):
    try:
        for n in range(1, 7):
            for x in range(n + 1):
                term(src, x, n - x)
    except ValueError:
        return "0"
    return src


def utility(src, r, j):
    total = 0
    for z in "01":
        group = [a for a in r if a[j] == z]
        if not group:
            continue
        for k in range(3, 7):
            x = sum(a[k] == "1" for a in group)
            total += term(src, x, len(group) - x)
    return total


def select(src, r):
    return max(range(3), key=lambda j: utility(src, r, j))


def propose(s, key, note, model="26b"):
    p = (
        TASK
        + "\nUntrusted strategy: "
        + note
        + "\nFor each nonempty probe outcome and target, x laws predict 1 and y laws predict 0 in that group. We SUM your expression across groups and targets and choose the highest sum. Write just one Python expression using only x,y, integers 0 to 24, + - * / min(a,b) max(a,b) and parentheses. No backticks or explanation."
    )
    return freeze(s.query(model, key, p, "note", 56))


def run(s):
    code = [
        {a: propose(s, f"{i}/{a}", n) for a, n in notes(i).items()} for i in range(6)
    ]
    rows = []
    for i, d in enumerate(code):
        labs = [lab(("cell", "threshold")[t % 2], f"math/{i}/{t}") for t in range(10)]
        v = list(map(values, labs))
        paths = {a: [select(src, r) for r in labs] for a, src in d.items()}
        rows.append(
            dict(
                block=i,
                code=d,
                paths=paths,
                optimal=mean(map(max, v)),
                scores={
                    a: mean(v[t][j] for t, j in enumerate(path))
                    for a, path in paths.items()
                },
            )
        )
    return dict(
        summary={
            a: dict(
                accuracy=mean(x["scores"][a] for x in rows),
                optimal=sum(x["scores"][a] == x["optimal"] for x in rows),
                vs_private=contrast(
                    [x["scores"][a] for x in rows],
                    [x["scores"]["private"] for x in rows],
                ),
            )
            for a in code[0]
        },
        rows=rows,
    )


if __name__ == "__main__":
    main(run)
