import ast
import json
from lens_start import read
from lens_world import score
from shake_lab import tree


def variants(x):
    result = []
    src = ast.unparse(tree(x))
    for node in ast.walk(ast.parse(src, mode="eval")):
        if isinstance(node, ast.BinOp):
            children = [node.left, node.right]
        elif isinstance(node, ast.Call):
            children = node.args
        else:
            continue
        for child in children:
            code = (
                src[: node.col_offset]
                + "("
                + ast.unparse(child)
                + ")"
                + src[node.end_col_offset :]
            )
            result.append(ast.unparse(ast.parse(code, mode="eval")))
    return list(dict.fromkeys(result))


def check(t):
    x = t["best"]
    i = t["i"]
    scores = {}
    for v in variants(x):
        try:
            scores[v] = score(i, v)
        except ValueError:
            scores[v] = None
    best = min(
        (v for v in scores if scores[v] is not None), key=scores.get, default=None
    )
    base = score(i, x)
    return dict(
        i=i,
        expr=x,
        base=base,
        count=len(scores),
        simple=best,
        simple_loss=scores.get(best),
        effect=round(scores[best] - base, 6) if best else None,
        tests=scores,
    )


def run():
    ts = read("after")["groups"]["inspector"]
    records = list(map(check, ts))
    return dict(effects=[r["effect"] for r in records], records=records)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
