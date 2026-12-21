from collections import Counter
from encore_routing import query, status, archived, paired
from lever_stories import story, ask, properties, RULES
from lever_compiler import decode
from lever_execute import answer
from muse_session import main


def count(rows):
    hits = [[r[k] == [k, k] for k in "EQ"] for r in rows]
    return dict(
        total=sum(r[k].count(k) for r in rows for k in "EQ"),
        stable=sum(map(sum, hits)),
        pairs=sum(map(all, hits)),
        normal=sum(r[k][0] == k for r in rows for k in "EQ"),
        by_role=hits,
    )


def evaluate(s, model, n):
    slots = []
    rows = []
    states = Counter()
    for i in range(6):
        r = {}
        for k in "EQ":
            r[k] = []
            for j in range(2):
                msg, options = ask(story(i, k), j)
                key = (
                    f"stories/{i}/{k}/{j}"
                    if n == 128
                    else f"accounts/{model}/{i}/{k}/{j}"
                )
                z = query(s, model, key, msg, n)
                v = decode(answer(z), options)
                state = status(z, v is not None)
                slots.append((i, k, j, state))
                states[state] += 1
                r[k].append(v)
        rows.append(r)
    if n == 128:
        s.close()
    return dict(**count(rows), states=states, records=rows, retry=retry_specs(slots))


def retry_specs(slots):
    return [(i, k, j) for i, k, j, state in slots if state == "timeout"]


def fixed(rows, replacements):
    updated = [{k: vs.copy() for k, vs in r.items()} for r in rows]
    for i, k, j, v in replacements:
        updated[i][k][j] = v
    return updated


def retry(s, model, base):
    changes = []
    states = Counter()
    for i, k, j in base["retry"]:
        prompt, options = ask(story(i, k), j)
        z = s.ask(
            model,
            f"retry/{model}/{i}/{k}/{j}",
            prompt,
            1024,
            300,
            think="low" if model == "muse" else False,
        )
        v = decode(answer(z), options)
        states[status(z, v is not None)] += 1
        changes.append((i, k, j, v))
    rows = fixed(base["records"], changes)
    return dict(**count(rows), records=rows, retry_states=states)


def run(s):
    if any(properties(t) != [k[0] == "Q"] * 6 for k, t in RULES.items()):
        raise ValueError("property")
    out = dict(
        historical=evaluate(archived("stories"), "gemma", 128),
        muse=evaluate(s, "muse", 1024),
        gemma=evaluate(s, "gemma", 1024),
    )
    out["paired"] = paired(*(sum(out[m]["by_role"], []) for m in ["muse", "gemma"]))
    out["sensitivity"] = {m: retry(s, m, out[m]) for m in ["gemma", "muse"]}
    return out


if __name__ == "__main__":
    main(run)
