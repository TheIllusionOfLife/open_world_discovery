from muse_session import main
from muse_session import panels, query_prompt, METHODS, measure, summary
from muse_menus import read


def changes(a, b):
    pairs = list(zip(a, b, strict=True))
    return [
        pairs.count(z)
        for z in [(False, True), (True, False), (True, True), (False, False)]
    ]


def run(s):
    old = [
        r
        for r in read("session")["records"]
        if r["model"] == "gemma" and r["a"] == "concrete"
    ]
    rows = {"base": old}
    for a, t, n in (("direct", False, 512), ("long", True, 1024)):
        rows[a] = [
            measure(
                m,
                s.ask(
                    "gemma",
                    f"{a}/{i}",
                    query_prompt(m, METHODS["concrete"]),
                    n,
                    think=t,
                ),
            )
            for i, m in enumerate(panels()["cal"])
        ]
    return dict(
        metrics={a: summary(rs) for a, rs in rows.items()},
        paired=changes(
            [r["hit"] for r in rows["direct"]], [r["hit"] for r in rows["long"]]
        ),
        records=rows,
    )


if __name__ == "__main__":
    main(run)
