from relay import main
from random import Random
from dissent_field import split, near, ds, DEV, avg
from dissent_clash import case, ask, choose, summary


def winner(v):
    return v.index(min(v))


def fee(n):
    return (n + 3) * 0.25


def validate(x, n):
    k, p = x["k"], x["part"]
    src = split(k)[0]
    hold = split(k)[p]
    ids = list(range(len(hold)))
    Random(f"on/{k}/{p}/{x['i']}").shuffle(ids)

    def ratios(sample):
        def err(b):
            return sum(
                abs(
                    hold[j][-1]
                    - sum(src[t][-1] for t in near(ds(k, p)[j], x["base"] + b, 3)) / 3
                )
                for j in sample
            )

        return [round(100 * err(x["batches"][a]) / err([]), 6) for a in x["ids"]]

    return ratios(ids[:n]), ratios(ids[n:])


def episode(s, k, p):
    x = case(k, p, 200)
    profiles = {n: validate(x, n) for n in (2, 4, 8)}
    valid, test = profiles[8]
    win = winner(valid)
    picks = {}
    loss = dict(cover=test[1], spread=test[0], best=min(test), random=avg(test))
    for n, (a, b) in profiles.items():
        loss[f"net{n}"] = b[winner(a)] + fee(n) - b[1]
    loss["direct"] = test[win]
    for mode in ("number", "verdict"):
        js = []
        for i, order in enumerate(([0, 1], [1, 0])):
            opts = [
                f"error {valid[j]:.6f}"
                if mode == "number"
                else ("passed" if j == win else "failed")
                for j in order
            ]
            msg = (
                "I tested two predictors on eight local cases. Select the lower error."
                if mode == "number"
                else "Local inspector tested both predictors. Choose the one that passed."
            )
            ans = ask(s, f"{k}/{p}/{mode}/{i}", msg, opts)
            js.append(choose(ans, order))
        picks[mode] = js
        loss[mode] = avg(test[j] for j in js)
    return dict(k=k, case=x, profiles=profiles, win=win, picks=picks, loss=loss)


def run(s):
    rows = [episode(s, k, p) for k in DEV for p in range(1, 5)]
    return dict(
        metrics=summary(rows),
        read={
            a: dict(
                hits=sum(j == t["win"] for t in rows for j in t["picks"][a]),
                stable=sum(len(set(t["picks"][a])) == 1 for t in rows),
            )
            for a in rows[0]["picks"]
        },
        records=rows,
    )


if __name__ == "__main__":
    main(run)
