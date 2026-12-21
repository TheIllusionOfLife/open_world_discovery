from collections import Counter
from muse_session import main
from encore_routing import query, archived, status
from lever_advice import answer, parse, PAIRS, NOTES, compare, prompt, measure


def table(raw, spaces):
    return parse("".join(raw.split()) if spaces else raw, 1)[0]


def reassign(answers):
    return {
        k: dict(
            self=answers[a]["self"], field=answers[a][k[0]], replay=answers[a][other[0]]
        )
        for a, b in PAIRS
        for k, other in [(a, b), (b, a)]
    }


def passes(metrics):
    z = metrics["all"]
    return all(
        round(z[a]["unseen"] - z["field"]["unseen"], 6) >= 0.03
        for a in ["self", "replay"]
    ) and all(
        metrics[k]["field"]["unseen"] < metrics[k]["self"]["unseen"]
        for k in ["edge", "vote"]
    )


def analyze(s, model, budget):
    past = budget == 128
    answers = {}
    states = Counter()
    for a, b in PAIRS:
        answers[a] = {}
        for role in NOTES:
            key = f"advice/{a}/{role}" if past else f"tables/{model}/{a}/{role}"
            z = query(s, model, key, prompt(a, role), budget)
            raw = answer(z)
            states[status(z, table(raw, False) is not None)] += 1
            answers[a][role] = raw
    if past:
        s.close()
    rows = reassign(answers)

    def parse_all(spaces):
        return {
            k: {a: table(v, spaces) for a, v in record.items()}
            for k, record in rows.items()
        }

    strict = parse_all(False)
    metrics = compare(strict)
    pairs = {
        a: {
            arm: sum(round(5 * measure(k, strict[k][arm])["unseen"]) for k in (a, b))
            for arm in strict[a]
        }
        for a, b in PAIRS
    }
    return dict(
        strict=metrics,
        spaces=compare(parse_all(True)),
        passed=passes(metrics),
        states=states,
        errors_per_ten=pairs,
        records=strict,
    )


def run(s):
    return dict(
        historical=analyze(archived("advice"), "gemma", 128),
        muse=analyze(s, "muse", 1024),
        gemma=analyze(s, "gemma", 1024),
    )


if __name__ == "__main__":
    main(run)
