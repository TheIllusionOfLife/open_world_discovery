import json
from transfer_posterior import solve, accuracy, optimal, H, D, P


def result(m, c=0):
    v = solve(P, 4 - c)
    solo = optimal(6 - c)
    a, b = [accuracy(v, q) - solo for q in [H, D]]
    return dict(
        shift=solo + (1 - m) * b,
        mix=solo + 0.75 * m * a + 0.25 * (1 - m) * b,
        shuffle=solo + (0.75 * m + 0.25 * (1 - m)) * (0.75 * a + 0.25 * b),
        always=accuracy(v, P),
        solo=solo,
    )


if __name__ == "__main__":
    print(json.dumps([result(0.85), result(1), result(0.85, 1)], indent=2))
