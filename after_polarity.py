import json
from random import Random
from statistics import mean
from after_worlds import worlds, bench, score


def case(split, i, j):
    rng = Random(f"coding/{split}/{i}/{j}")
    order = rng.sample(range(3), 3)
    f = (i + j) % 2
    mask = [f, rng.randrange(2), rng.randrange(2)]
    rows = [
        (tuple(x[k] ^ mask[k] for k in order), y, w) for x, y, w in worlds(split, i)[j]
    ]
    rng.shuffle(rows)
    a, b, c = map(order.index, range(3))
    return rows, (a, c, b) if f else (a, b, c), (a, b, c)


def page(split, i, j):
    rows = case(split, i, j)[0]
    return "ABC target weight\n" + "\n".join(
        "".join(map(str, x)) + f" {y} {w}" for x, y, w in rows
    )


def run():
    for j in range(2):
        data = []
        for i in range(24):
            rows, t, old = case("dev", i, j)
            data.append(bench(rows) | dict(read=score(rows, t), reuse=score(rows, old)))
        yield {k: mean(d[k] for d in data) for k in data[0]}


if __name__ == "__main__":
    print(json.dumps(list(run()), indent=2))
