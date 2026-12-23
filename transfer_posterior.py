import json
from functools import cache
from transfer_screen import match, exact_hit, optimal, policy

H = exact_hit(6)
P = match(H, 0.25)
D = match(H, 1)


def accuracy(v, p):
    return 0.55 + 0.35 * (v[0] * p + sum(v[1:]) * (1 - p) / 3)


@cache
def solve(p, n, fixed=False):
    @cache
    def dp(w, k):
        if not k:
            j = max(range(4), key=w.__getitem__)
            return tuple(int(i == j) for i in range(4))

        def action(a):
            def child(yes):
                return dp(
                    tuple(
                        x * ((18 if i == a else 11) if yes else (2 if i == a else 9))
                        for i, x in enumerate(w)
                    ),
                    k - 1,
                )

            return tuple(
                (x * (18 if i == a else 11) + y * (2 if i == a else 9)) / 20
                for i, (x, y) in enumerate(zip(child(True), child(False)))
            )

        if fixed:
            return action((n - k) % 4)
        return max(
            map(action, range(4)), key=lambda v: sum(a * b for a, b in zip(w, v))
        )

    return dp((p,) + ((1 - p) / 3,) * 3, n)


def run():
    return {
        label: dict(
            active=accuracy(solve(P, 4), q),
            fixed=accuracy(solve(P, 4, True), q),
            solo=optimal(6),
            gate=policy(q, optimal(2))["gate"],
        )
        for label, q in (("mixed", P), ("shifted", D), ("normal", H))
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
