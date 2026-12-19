"""Export physical usage separately from simulated deployment and arm budgets."""

import argparse
import json
import sqlite3
from pathlib import Path
from statistics import mean
from frontier_consult import ROOT

FIELDS = set(
    "run_id condition seed model_version episode task_family task_id policy_version input_tokens output_tokens tool_calls cost external_interactions score status".split()
)
LOGS = "learn message factor scope questions consult cut enum formula dialogue swap induce second audit".split()


def read(k):
    return json.loads((ROOT / f"frontier_{k}.json").read_text())


def arm(k, key):
    p = key.split("/")
    if k == "message":
        return p[0]
    if k in ("factor", "induce"):
        return p[1]
    if k == "dialogue":
        if p[-1] == "reply":
            return p[1] + "/peer"
        if p[-1].startswith(("group", "solo", "reconnect")):
            return ["live", "replay", "vote"][int(p[0]) // 6]
        return "ballots"
    if k == "swap":
        if p[0] in ("old", "new"):
            return p[0] + "/peer"
        return ["old/live", "old/replay", "new/live", "new/replay"][int(p[0]) // 6]
    return p[-1]


def calls(k):
    doc = read(k)
    log = list(map(json.loads, (ROOT / f"frontier_{k}.jsonl").read_text().splitlines()))
    if len(log) != doc["calls"] or len({r["key"] for r in log}) != len(log):
        raise ValueError(k)
    if [sum(r["tokens"][j] for r in log) for j in (0, 1)] != doc["tokens"]:
        raise ValueError("token mismatch")
    for r in log:
        key = r["key"]
        a = arm(k, key)
        score = None
        family = k
        if k in ("cut", "enum"):
            _, i, t, _ = key.split("/")
            z = doc["result"]["blocks"][int(i)][int(t)]
            family = z["family"]
            score = z["scores"][a]
        yield dict(
            run_id=k,
            condition=a,
            seed=r["body"]["options"]["seed"],
            model_version=r["digest"],
            episode=k,
            task_family=family,
            task_id=key,
            policy_version=f"{k}/{key}",
            input_tokens=r["tokens"][0],
            output_tokens=r["tokens"][1],
            tool_calls=int(
                k in ("cut", "enum") or (k == "questions" and a in ("0", "1"))
            ),
            cost=0,
            external_interactions=0,
            score=score,
            status=r["reason"],
            kind="inference",
        )


def deployments():
    profile = next(calls("second"))["model_version"]
    for r in read("second")["result"]["policies"]:
        i = r["block"]
        for a, j in r["choices"].items():
            ep = 0 if a == "before" else 2 if a.endswith("2") else 1
            parent = a[:-1] if ep == 2 and a != "facts2" else "before"
            for t, z in enumerate(r["labs"]):
                v = z["actions"][j]
                yield dict(
                    run_id="transfer",
                    condition=a,
                    seed=i,
                    model_version=profile,
                    episode=str(ep),
                    task_family="quadratic" if t < 5 else "piecewise",
                    task_id=f"{i}/{t}/{a}",
                    policy_version=f"second/{i}/choose/{a}",
                    parent=f"second/{i}/choose/{parent}" if ep else None,
                    input_tokens=0,
                    output_tokens=0,
                    tool_calls=v["spent"],
                    cost=0,
                    external_interactions=0,
                    score=v["accuracy"],
                    status="exact" if v["accuracy"] == 1 else "partial",
                    kind="solver",
                    action=j,
                    survivors=v["consistent"],
                    law=v["prediction"],
                )


def external():
    for i, file in enumerate(["consultation", "consultation2"], 1):
        d = json.loads((ROOT / f"{file}.json").read_text())
        yield dict(
            run_id="external",
            condition="live",
            seed=None,
            model_version=d["model_label"],
            episode=str(i),
            task_family="consultation",
            task_id=file,
            policy_version=file,
            input_tokens=None,
            output_tokens=None,
            tool_calls=0,
            cost=d["incremental_fees"],
            external_interactions=1,
            score=None,
            status="received",
            kind="batch",
            latency_upper_ms=d["observed_complete_ms"],
            words=sum(len(v.split()) for v in d["answers"]),
        )


def export(path, rows):
    path.mkdir(parents=True, exist_ok=False)
    columns = sorted(FIELDS | {"kind"})
    with (
        sqlite3.connect(path / "events.sqlite") as db,
        (path / "events.jsonl").open("x") as f,
    ):
        db.execute(
            "CREATE TABLE events ("
            + ",".join(columns)
            + ",payload, PRIMARY KEY (run_id,task_id))"
        )
        for row in rows:
            text = json.dumps(row, sort_keys=True, ensure_ascii=False)
            print(text, file=f)
            db.execute(
                "INSERT INTO events VALUES ("
                + ",".join("?" for _ in range(len(columns) + 1))
                + ")",
                [row[k] for k in columns] + [text],
            )
    db.close()


def tokens(x):
    return sum(r["input_tokens"] + r["output_tokens"] for r in x)


def summary(path=None):
    costs = {k: list(calls(k)) for k in LOGS}
    local = sum(costs.values(), [])
    deploy = list(deployments())
    batches = list(external())
    if path:
        export(path, local + deploy + batches)
    metrics = {}
    for a in ["live2", "static2", "replay2", "private2"]:
        v = [x for x in deploy if x["condition"] == a]
        exact = sum(r["score"] == 1 for r in v)
        # Charge the shared practice and question prefix once to each standalone arm.
        charged = (
            costs["questions"]
            + [r for r in costs["consult"] if r["condition"] == a[:-1]]
            + [
                r
                for r in costs["second"]
                if r["condition"] == "ask"
                or r["task_id"].endswith("/write/" + a[:-1])
                or r["condition"] == a
            ]
        )
        if len(charged) != 48:
            raise ValueError("incomplete arm")
        metrics[a] = dict(
            calls=len(charged),
            local_tokens=tokens(charged),
            perfect=exact,
            unique_fit=sum(r["survivors"] == 1 for r in v),
            measurements=sum(r["tool_calls"] for r in v),
            local_tokens_per_perfect=tokens(charged) / exact if exact else None,
            accuracy=mean(r["score"] for r in v),
            family={
                f: mean(r["score"] for r in v if r["task_family"] == f)
                for f in ("quadratic", "piecewise")
            },
        )
    return dict(
        total_calls=len(local),
        tokens=tokens(local),
        runs={k: dict(calls=len(v), tokens=tokens(v)) for k, v in costs.items()},
        external=batches,
        deployments=len(deploy),
        standalone=metrics,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path)
    print(json.dumps(summary(parser.parse_args().export), indent=2))
