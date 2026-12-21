from collections import Counter
import json
from lever_execute import FLAGS, answer, grade, task, parse
from muse_menus import ROOT
from muse_session import Session, main


def archived(k):
    return Session(ROOT / f"lever_{k}.jsonl", None, None)


def read(k):
    return json.loads((ROOT / f"encore_{k}.json").read_text())["result"]


def status(z, valid):
    if z["seconds"] > z["limit"]:
        return "timeout"
    if z["reason"] != "stop":
        return z["reason"]
    return "ok" if valid else "format"


def stability(hits):
    return sum(map(all, zip(*hits, strict=True)))


def paired(a, b):
    out = dict(both=0, muse=0, gemma=0, neither=0)
    for x, y in zip(a, b, strict=True):
        out["both" if x and y else "muse" if x else "gemma" if y else "neither"] += 1
    return out


def query(s, model, key, prompt, budget):
    return s.ask(
        model, key, prompt, budget, 90, think="low" if model == "muse" else False
    )


def batch(s, model, budget):
    rows = []
    past = model == "gemma" and budget == 192
    for i, f in enumerate(FLAGS):
        p, order, keys = task(f)
        key = f"execute/{i}" if past else f"routing/{model}/{budget}/{i}"
        z = query(s, model, key, p, budget)
        valid = parse(answer(z), 8, "ABC", 2)[0] is not None
        rows.append(dict(hits=grade(answer(z), order, keys), state=status(z, valid)))
    if past:
        s.close()
    hits = [r["hits"] for r in rows]
    return dict(
        total=sum(map(sum, hits)),
        stable=stability(hits),
        states=Counter(r["state"] for r in rows),
        by_request=list(map(sum, hits)),
        hits=hits,
    )


def run(s):
    out = {}
    for n in [192, 1024]:
        out[str(n)] = dict(muse=batch(s, "muse", n))
    for n in [192, 1024]:
        a = out[str(n)]
        a["gemma"] = batch(archived("execute") if n == 192 else s, "gemma", n)
        a["paired"] = paired(sum(a["muse"]["hits"], []), sum(a["gemma"]["hits"], []))
    return out


if __name__ == "__main__":
    main(run)
