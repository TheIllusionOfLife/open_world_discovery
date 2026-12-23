import json
from transfer_posterior import accuracy, solve, optimal, D, P


def point(w):
    v = solve((P + w * D) / (1 + w), 4)
    return accuracy(v, P), accuracy(v, D)


def mix(a, b, floor):
    return a[0] + (floor - a[1]) * (b[0] - a[0]) / (b[1] - a[1])


def run():
    goal = optimal(6) + 0.01
    floor = optimal(6) - 0.03

    def bound(i):
        a, b = point(i / 100)
        return a + i / 100 * (b - floor)

    k = min(range(201), key=bound)
    pts = [point(i / 100) for i in range(201)]
    witness = max(
        [a for a, b in pts if b >= floor]
        + [mix(x, y, floor) for x in pts for y in pts if x[1] < floor < y[1]],
        default=None,
    )
    return dict(
        goal=goal,
        floor=floor,
        weight=k / 100,
        support=point(k / 100),
        upper=bound(k),
        feasible_lower=witness,
        max_shifted=accuracy(solve(D, 4), D),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
