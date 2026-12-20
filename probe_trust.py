from probe_rewire import GATES, apply, donors, partition, loss, avg
from relay import main

MASKS = (1, 12, 7, 10)


def trust(ans, i):
    return (ans if ans in ("A", "B") else "A") == ("B" if i % 2 else "A")


def message(i, history, truth, seen):
    mask = MASKS[i % 4]
    x = (5 * i + 3) % 16
    reading = (
        f"Just now command {x:04b} produced actual wires {x ^ (mask if truth else 0):04b}."
        if seen
        else ""
    )
    options = ["apply sheet", "ignore sheet"][:: (-1 if i % 2 else 1)]
    return f"""This panel either passes all four bits unchanged or flips the marked bits. The repair sheet says flip mask {mask:04b} (1 means flip). The last four sheets were all {"right" if history else "wrong"}. {reading} A: {options[0]}. B: {options[1]}. Pick one letter only."""


def summary(rows):
    return {
        a: dict(
            correct=avg(int(r["answers"][a] == r["truth"]) for r in rows),
            error=avg(r["scores"][a] for r in rows),
            follow=avg(int(r["answers"][a]) for r in rows),
        )
        for a in rows[0]["answers"]
    }


def run(s):
    rows = []
    invalid = 0
    for i, g in enumerate(g for g in GATES for _ in MASKS):
        p = donors(g)[0]
        ok = loss(g, p, partition(g)[1])
        bad = loss(g, apply(p, MASKS[i % 4]), partition(g)[1])
        for h in (False, True):
            blind = s.query(
                "26b", f"{i}/{h}/blind", message(i, h, False, False), "note", 8
            )
            invalid += blind not in ("A", "B")
            for truth in (False, True):
                a = s.query(
                    "26b", f"{i}/{h}/{truth}", message(i, h, truth, True), "note", 8
                )
                invalid += a not in ("A", "B")
                answers = dict(
                    blind=trust(blind, i),
                    seen=trust(a, i),
                    always=True,
                    never=False,
                    verified=truth,
                )
                rows.append(
                    dict(
                        i=i,
                        history=h,
                        truth=truth,
                        answers=answers,
                        scores={
                            k: ok if v == truth else bad for k, v in answers.items()
                        },
                    )
                )
    return dict(
        metrics=summary(rows),
        invalid=invalid,
        history={
            str(h): summary([r for r in rows if r["history"] == h])
            for h in (True, False)
        },
        records=rows,
    )


if __name__ == "__main__":
    main(run)
