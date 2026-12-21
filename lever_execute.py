from muse_session import main
from itertools import product

FLAGS = list(product(range(2), repeat=3))


def answer(z):
    return z["raw"] if z["reason"] == "stop" and z["seconds"] <= z["limit"] else ""


def parse(raw, n, alphabet="01", width=8):
    xs = raw.split()
    if len(xs) != n or any(len(t) != width or not set(t) <= set(alphabet) for t in xs):
        return [None] * n
    return xs


def task(flags):
    shift, reverse, flip = flags
    order = list(range(8))[:: (-1 if flip else 1)]
    keys = []
    lines = []
    for i in order:
        g, left, r = [("BCA" if shift else "ABC")[(i + j) % 3] for j in range(3)]
        rows = [f"{g}=switch", f"{left}=left", f"{r}=right"]
        data = ", ".join(rows[::-1] if reverse else rows)
        v = (i // 3) % 2
        if i == 7:
            v = 1
        keys.append(g + (r if v else left))
        lines.append(f"Unit {i}. {data}. Switch reads {v}.")
    return (
        "Policy: always test the switch first. For 0 test left next, for 1 test right next. Write a two-letter sequence per unit (first and second tests). In displayed order, exactly eight pairs separated by spaces. No other text.\n"
        + "\n".join(lines),
        order,
        keys,
    )


def grade(raw, order, keys):
    hits = [False] * 8
    for j, t, k in zip(order, parse(raw, 8, "ABC", 2), keys, strict=True):
        hits[j] = t == k
    return hits


def run(s):
    rows = []
    for i, f in enumerate(FLAGS):
        p, order, keys = task(f)
        z = s.ask("gemma", f"execute/{i}", p, 192, 90, think=False)
        hits = grade(answer(z), order, keys)
        rows.append(dict(flags=f, expected=keys, order=order, hits=hits))
    return dict(
        metrics=dict(
            total=sum(sum(r["hits"]) for r in rows),
            stable=sum(map(all, zip(*(r["hits"] for r in rows)))),
            by_request=[sum(r["hits"]) for r in rows],
        ),
        records=rows,
    )


if __name__ == "__main__":
    main(run)
