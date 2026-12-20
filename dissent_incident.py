from relay import main
from dissent_scout import results, score, parse
from dissent_fleet import family, vote
from dissent_clash import read
from dissent_ring import report, avg


def bits(ids):
    return " ".join(f"{i:04b}" for i in sorted(ids)) or "none"


def incident(r):
    q = tuple(r["plans"]["repair"])
    masks = family(0)
    v = results(q)
    i = max(r["train"], key=lambda i: v[i][::-1])
    changed = masks[i]
    updates = vote(masks, {a: a in changed for a in (0, *q)})
    return dict(id=i, broken=sorted(updates - changed), changed=sorted(changed))


def alternative(r, rows):
    return next(
        t for t in map(incident, rows) if t["id"] in r["train"] and t != incident(r)
    )


def trial(s, r, other, matched=None):
    a = incident(r)
    b = incident(other)
    q = tuple(r["plans"]["repair"])
    msg = f"Data only. Two 4-bit strings separated by space. Device 0000 changed. Changes are single, all, matching one or two bits of 0000 or equal values in two positions. Old probes {bits(q)}. Redesign two probes to infer changes without marking unchanged devices."

    def note(t):
        return (
            f" Audit: changed {bits(t['changed'])}. Falsely marked {bits(t['broken'])}."
        )

    ps = {
        k: parse(
            s.query("26b", f"{r['i']}/{k}", msg + n + " Only two strings.", "note", 18)
        )
        for k, n in (
            dict(matched=note(matched))
            if matched
            else dict(
                again="",
                real=note(a),
                other=note(b),
                safety=" As safety officer I want independent probes to prevent updating unaffected groups.",
            )
        ).items()
    }
    ps["old"] = q
    return dict(
        i=r["i"],
        actual=a,
        other=b,
        plans=ps,
        loss={k: score(v, r["test"]) for k, v in ps.items()},
        **{
            m: {k: avg(results(v)[i][j] for i in r["test"]) for k, v in ps.items()}
            for j, m in enumerate(("missed", "broke"))
        },
    )


def run(s):
    rows = read("scout")["records"]
    rs = [trial(s, r, rows[i - 1]) for i, r in enumerate(rows)]
    for r, t in zip(rows, rs, strict=True):
        t["matched"] = alternative(r, rows)
        extra = trial(s, r, r, t["matched"])
        for k in ("plans", "loss", "missed", "broke"):
            t[k]["matched"] = extra[k]["matched"]
    return dict(
        metrics={a: report(rs, a) for a in ("loss", "missed", "broke")},
        same=sum(t["actual"] == t["other"] for t in rs),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
