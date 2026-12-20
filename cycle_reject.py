from statistics import mean
from relay import main
from cycle_practice import groups, log
from cycle_facts import estimate


def mirror(events):
    return [(b, "R" if a == "L" else "L", y) for b, a, y in events]


def conflict(events):
    return any(
        {a for k, a, y in events if b == k and not y} == set("LR") for b in range(2)
    )


def run(s):
    results = {}
    for wrong in (0, 1):
        cases = []
        for g in groups():
            archive = mirror(g["archive"]) if wrong else g["archive"]
            for b, own in enumerate(g["own"]):
                lab = "AB"[:: 1 - 2 * ((g["i"] + b) % 2)]
                msg = f"Personal {log(own)}\nSource {log(archive)}\nReject if and only if BOTH L and R show success=0 for the SAME state across the records. Otherwise accept. {lab[0]} reject, {lab[1]} accept."
                action = s.query(
                    "26b", f"{wrong}/{g['i']}/{b}", msg, "json", labels="AB"
                )
                reject = action == lab[0]
                impossible = conflict(own + archive)
                default = estimate(own, g["truth"])
                take = estimate(archive, g["truth"])
                cases.append(
                    dict(
                        detectable=impossible,
                        reject=reject,
                        correct=action is not None and reject == impossible,
                        invalid=action is None,
                        always=take,
                        private=default,
                        model=default if reject else take,
                        check=default if impossible else take,
                    )
                )
        results["wrong" if wrong else "same"] = {
            k: mean(r[k] for r in cases) for k in cases[0]
        } | dict(cases=cases)
    return results


if __name__ == "__main__":
    main(run)
