import json
from muse_arena import world, avg, pick, cut, IDS, cost as cost


def flips(e, shared):
    return (
        [1 - e, 0, 0, e] if shared else [(1 - e) ** 2, e * (1 - e), e * (1 - e), e**2]
    )


def prior(skew, i):
    return [7 if j == i else 1 for j in IDS] if skew else [1 / 8] * 8


def predict(y, w):
    return "".join(
        str(int(sum(t for b, t in zip(col, w) if b == "1") > sum(w) / 2 + 1e-10))
        for col in y
    )


def paths(m, y, p, adaptive):
    a = pick(m, y, IDS, IDS, p[0])
    for t in [0, 1]:
        g = cut(IDS, m[a])[t]
        b = pick(m, y, g if adaptive else IDS, [j for j in IDS if j != a], p[1])
        for w in [0, 1]:
            yield (
                a,
                b,
                t,
                w,
                [int(m[a][i] != str(t)) + 2 * int(m[b][i] != str(w)) for i in IDS],
            )


def evaluate(m, y, p, adaptive, prior, w):
    errors = [0, 0]
    for *_, masks in paths(m, y, p, adaptive):
        post = [u * w[j] for u, j in zip(prior, masks)]
        if not sum(post):
            continue
        exact = [int(j == 0) for j in masks]
        for i, z in enumerate([exact if sum(exact) else [1] * 8, post]):
            pred = predict(y, z)
            errors[i] += sum(
                weight * sum(c[j] != v for c, v in zip(y, pred))
                for j, weight in enumerate(post)
            )
    return [100 * e / sum(prior) / len(y) for e in errors]


def run():
    rows = []
    metrics = {}
    for skew in (False, True):
        for e, c in [(0, False), (0.1, False), (0.25, False), (0.25, True)]:
            key = f"{skew}/{e}/{c}"
            metrics[key] = {}
            for p in ["BB", "BV", "VV"]:
                es = [
                    sum(
                        (
                            evaluate(
                                *world("drift", i),
                                p,
                                a,
                                prior(skew, i % 8),
                                flips(e, c),
                            )
                            for a in (False, True)
                        ),
                        [],
                    )
                    for i in range(64)
                ]
                metrics[key][p] = list(map(avg, zip(*es)))
                rows.append(dict(key=key, plan=p, loss=es))
    return dict(metrics=metrics, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
