from probe_design import lab, ABC, bits, avg, summarize
from probe_goal import parse
from relay import main


def risk(y, t, noise, prior):
    loss = 0
    for b in (0, 1):
        weights = [
            p * (1 - noise if v == b else noise) for p, v in zip(prior, t, strict=True)
        ]
        total = sum(weights)
        if not total:
            continue
        m = sum(p * v for p, v in zip(weights, y, strict=True)) / total
        loss += total * m * (1 - m)
    return 100 * loss


def case(i):
    b = i % 2
    for k in range(1000):
        w = lab(i, f"noisy-{k}")
        t, *others = w["tests"]
        prior = [0.75 if v == b else 0.25 for v in t]
        prior = [p / sum(prior) for p in prior]
        for y in w["future"]:
            alt = [risk(y, u, 0, prior) for u in others]
            low, high = [risk(y, t, n, prior) for n in (0.05, 0.4)]
            if low + 1 < min(alt) < high - 1:
                return dict(
                    y=y,
                    tests=w["tests"],
                    b=b,
                    prior=prior,
                    low=[low, *alt],
                    high=[high, *alt],
                    draws=k + 1,
                )
    raise ValueError(i)


def run(s):
    rows = []
    invalid = 0
    for i in range(12):
        w = case(i)
        order = [(j + i) % 3 for j in range(3)]
        losses = {}
        picks = {}
        for arm, note in [
            ("solo", ""),
            (
                "tech",
                "As calibration tech I would compare the new error rate with the information in the alternatives. Do not repeat blindly.",
            ),
        ]:
            choices = []
            for key, rate in [("low", 5), ("high", 40)]:
                options = " ".join(
                    f"{ABC[k]} {bits(w['tests'][j])} error {rate if j == 0 else 0}%"
                    for k, j in enumerate(order)
                )
                p = f"""Six equally likely laws before measuring. One predicted bit per law. Test {bits(w["tests"][0])} with 25% error read {w["b"]}. Target bits {bits(w["y"])}. Buy one more test minimizing expected squared target error. Independent errors. {options}. {note} One letter only."""
                ans = parse(s.query("26b", f"{arm}/{i}/{key}", p, "note", 8))
                invalid += ans is None
                choices.append(order[ABC.index(ans or "A")])
            picks[arm] = choices
            losses[arm] = avg(
                w[k][j] for k, j in zip(("low", "high"), choices, strict=True)
            )
        for a, fn in [
            ("best", min),
            ("repeat", lambda x: x[0]),
            ("alternative", lambda x: min(x[1:])),
            ("uniform", avg),
        ]:
            losses[a] = avg(fn(w[k]) for k in ("low", "high"))
        rows.append(dict(i=i, picks=picks, loss=losses, world=w))
    rates = {
        a: dict(
            switch=sum(t["picks"][a][0] == 0 and t["picks"][a][1] != 0 for t in rows),
            optimal_both=sum(t["loss"][a] == t["loss"]["best"] for t in rows),
            repeat=[sum(t["picks"][a][k] == 0 for t in rows) for k in (0, 1)],
        )
        for a in picks
    }
    return dict(
        scores=summarize(rows),
        rates=rates,
        invalid=invalid,
        draws=sum(r["world"]["draws"] for r in rows),
        records=rows,
    )


if __name__ == "__main__":
    main(run)
