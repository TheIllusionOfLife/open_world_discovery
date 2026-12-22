import json
from after_drift import delta, panels
from after_samples import change, summarize


def screen(s, a, old):
    x = change(s[:12], a, old)
    y = change(s[12:], a, old)
    return tuple(u if u == v else b for u, v, b in zip(x, y, old, strict=True))


def fresh(s, a, old):
    return change(s[12:], a, old)


def run(count, policies, start):
    data = list(panels(count, start))
    return {
        k: summarize(delta(r, rows, s, fn) for r, rows, s, _ in data)
        for k, fn in policies.items()
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                n: run(n, dict(pool=change, fresh=fresh, screen=screen), 512)
                for n in (0, 12)
            },
            indent=2,
        )
    )
