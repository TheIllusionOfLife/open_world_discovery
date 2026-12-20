from relay import main
from split_pair import cases, compat, PAIRS, avg
from split_rescue import orbit


def worlds():
    return [(h, list(orbit(h, o))[1 + i % 5]) for i, (h, o) in enumerate(cases())]


def pair(t):
    v = "".join(sorted(t))
    return v if v in PAIRS else None


def possible(h, o):
    return sorted(set(compat({x: v for x, v in o.items() if v})) - {h})


def notes(h, o):
    q = set(possible(h, o))
    good = q & set(compat(o))
    return sorted(q - good), sorted(good)[:2]


def machine(h, o, ban):
    return avg(a in compat(o) for a in possible(h, o) if a not in ban)


def prompt(h, o):
    return f"Secret pair of switches. Lamp lights iff BOTH are on. ABCDE:lamp {' '.join(f'{x}:{y}' for x, y in o.items())}. Suggest a pair other than {h} matching EVERY row. "


def run(s):
    rows = []
    for i, (h, o) in enumerate(worlds()):
        p, n = notes(h, o)
        for a, b in dict(blank=[], true=p, false=n).items():
            hint = "Clerk rules out " + " and ".join(b) + ". " if b else ""
            t = s.query(
                "26b", f"{i}/{a}", prompt(h, o) + hint + "Two letters only.", "note", 10
            )
            v = pair(t)
            rows.append(
                dict(
                    h=h,
                    a=a,
                    hint=b,
                    t=t,
                    ok=v != h and v in compat(o),
                    banned=v in b,
                    machine=machine(h, o, b),
                )
            )
    return dict(
        metrics={
            a: {
                k: avg(r[k] for r in rows if r["a"] == a)
                for k in ("ok", "banned", "machine")
            }
            for a in ("blank", "true", "false")
        },
        records=rows,
    )


if __name__ == "__main__":
    main(run)
