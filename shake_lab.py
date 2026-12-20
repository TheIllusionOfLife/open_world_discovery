"""A one-feature regression lab with an untouched mixture holdout."""

import ast
import csv
import json
import math
import operator
import re
from functools import cache
from hashlib import sha256
from pathlib import Path
from statistics import mean

NAMES = "csfwpgna"
BLOCKS = range(8)
OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
FUN = {"sqrt": math.sqrt, "log": math.log, "abs": abs, "min": min, "max": max}


@cache
def data():
    path = Path(__file__).parent / "evidence/shake_concrete.csv"
    if (
        sha256(path.read_bytes()).hexdigest()
        != "1d29049675151de40c36c838e63f15cc46900d0a4568cbf567e80987f2b62a36"
    ):
        raise ValueError("unexpected data")
    with path.open() as f:
        return tuple(tuple(map(float, r)) for r in list(csv.reader(f))[1:])


def mix(row):
    return tuple(round(x, 1) for x in row[:7])


@cache
def split(i):
    train, dev, test = [], [], []
    for r in data():
        key = str(mix(r))
        if int(sha256(key.encode()).hexdigest(), 16) % 5 == 0:
            test.append(r)
        elif int(sha256(f"develop/{i}/{key}".encode()).hexdigest(), 16) % 4 == 0:
            dev.append(r)
        else:
            train.append(r)
    return tuple(train), tuple(dev), tuple(test)


@cache
def tree(src):
    if len(src) > 100 or not re.fullmatch(r"[a-z0-9 .+*/(),-]+", src):
        raise ValueError("invalid expression")
    try:
        return ast.parse(src, mode="eval").body
    except SyntaxError as exc:
        raise ValueError("syntax") from exc


def feature(src, row):
    def walk(n):
        if type(n) is ast.Name and n.id in tuple(NAMES):
            return row[NAMES.index(n.id)]
        if (
            type(n) is ast.Constant
            and type(n.value) in (int, float)
            and 0 <= n.value <= 1000
        ):
            return float(n.value)
        if type(n) is ast.BinOp and type(n.op) in OPS:
            return OPS[type(n.op)](walk(n.left), walk(n.right))
        if (
            type(n) is ast.Call
            and isinstance(n.func, ast.Name)
            and n.func.id in FUN
            and not n.keywords
            and len(n.args) == (2 if n.func.id in ("min", "max") else 1)
        ):
            return FUN[n.func.id](*(walk(a) for a in n.args))
        raise ValueError("unsupported")

    try:
        val = walk(tree(src))
    except ArithmeticError as exc:
        raise ValueError("undefined") from exc
    if not math.isfinite(val) or abs(val) > 1e12:
        raise ValueError("unstable")
    return val


def project(y, q, n):
    dot = math.fsum(a * b for a, b in zip(y[:n], q[:n], strict=True))
    return [a - dot * b for a, b in zip(y, q, strict=True)]


def basis(columns, n):
    result = []
    for col in columns:
        size = math.hypot(*col[:n])
        for _ in range(2):
            for q in result:
                col = project(col, q, n)
        norm = math.hypot(*col[:n])
        if norm > 1e-9 * max(1, size):
            result.append([x / norm for x in col])
    return result


def residual(target, columns, n):
    for q in basis(columns, n):
        target = project(target, q, n)
    return target


@cache
def errors(i, src, hold=False):
    train, dev, test = split(i)
    rows = train + (test if hold else dev)
    columns = [
        [1.0] * len(rows),
        *zip(*(r[:8] for r in rows)),
        [math.log1p(r[7]) for r in rows],
        [feature(src, r) for r in rows],
    ]
    return tuple(residual([r[-1] for r in rows], columns, len(train))[len(train) :])


def rmse(values):
    return round(math.sqrt(mean(x * x for x in values)), 6)


def evaluate(i, src, hold=False):
    return rmse(errors(i, src, hold))


def run():
    return dict(
        sizes=[list(map(len, split(i))) for i in BLOCKS],
        develop={
            s: round(mean(evaluate(i, s) for i in BLOCKS), 6)
            for s in ("0", "c/w", "(c+s+f)/w", "c*log(a)", "s*log(a)")
        },
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
