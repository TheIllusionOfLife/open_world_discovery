from muse_session import main
import re
from random import Random
from muse_draft import POLICIES, task, encode, avg
from muse_menus import read

ABC = "ABCDEFGHI"
ARMS = ["solo", "fixed", "personal"]


def menu(i):
    return Random("plan/" + str(i)).sample(POLICIES, len(POLICIES))


def answer(t, i):
    lines = t.strip().splitlines()
    if lines and re.fullmatch(r"(?:[A-I]|\*\*[A-I]\*\*)", lines[-1].strip()):
        return menu(i)[ABC.index(lines[-1].strip().strip("*"))]


def notes(r, src):
    p = r["p"]
    v = p[0] + "V"
    t = [src["train"][j] for j in r["examples"]]
    return dict(
        solo="",
        fixed="Engineer: first balance law counts, then minimize immediate prediction errors. ",
        personal=f"Inspector: on your two training cases your errors were {t[0][p]:.1f}% and {t[1][p]:.1f}%. Switching only step two to minimize target errors gave {t[0][v]:.1f}% and {t[1][v]:.1f}%. ",
    )


def run(s):
    src = read("draft")
    rows = []
    for r in src["records"]:
        m, i = r["model"], r["i"]
        options = " ".join(k + "=" + encode(p, i) for k, p in zip(ABC, menu(i)))
        for a, n in notes(r, src).items():
            msg = (
                task(i)
                + f"Training: your deployed plan {encode(r['p'], i)} averaged {r['loss']:.1f}% error. "
                + n
                + "Pick one plan to retain. "
                + options
                + ". Return exactly one option letter A-I and nothing else."
            )
            z = s.ask(m, f"{m}/{i}/{a}", msg, think=False if m == "gemma" else "low")
            q = (
                answer(z["raw"], i)
                if z["reason"] == "stop" and z["seconds"] <= z["limit"]
                else None
            )
            p = q or r["p"]
            rows.append(
                dict(
                    m=m,
                    i=i,
                    a=a,
                    old=r["p"],
                    valid=bool(q),
                    plan=p,
                    gain=r["loss"] - src["metrics"][p],
                )
            )

    def stats(rs):
        return dict(
            valid=sum(r["valid"] for r in rs),
            plans=[r["plan"] for r in rs],
            gain=avg(r["gain"] for r in rs),
        )

    return dict(
        metrics={a: stats([r for r in rows if r["a"] == a]) for a in ARMS}, records=rows
    )


if __name__ == "__main__":
    main(run)
