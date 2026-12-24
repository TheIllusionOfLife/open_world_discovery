from decision_lab import recovery
from pathlib import Path
import json
import sys
from transfer_teach import Session
from transfer_inquiry import lesson
from transfer_teach import note, Random


def decode(x, j):
    return "AB".index(x) ^ j if x in ("A", "B") else None


def panel(i):
    ids = [f"R{710 + 3 * i + j}" for j in range(3)]
    x = (i // 2) % 2
    y = (i // 4) % 2
    return ids, [[x, 1 - x, y], [y, y, x]], i % 2, (i % 2) ^ x


def table(i, v, names=("red", "blue")):
    ids = panel(i)[0]
    return ", ".join(
        ids[j] + "=" + names[v[j]] for j in Random(f"forecast/{i}").sample(range(3), 3)
    )


def context(i):
    a = panel(i)[0]
    return f"Exactly one of {a[0]} and {a[1]} is always accurate. The third station is ruled out."


def summarize(rows):
    return list(map(sum, zip(*rows)))


def run(s):
    rows = [[], []]
    for i in range(12):
        ids, bits, h, truth = panel(i)
        m = note(s.ask(lesson(i, 0)))
        tests = [table(i, v) for v in bits]
        q = f"Private rule: {m}\n{context(i)} Test U: {tests[0]}. Test V: {tests[1]}."
        for k, task in enumerate(
            [
                f"Predict the results of U then V if {ids[0]} is accurate, then U and V if {ids[1]} is accurate. Reply only four color words in that order.",
                "Restate all station names and available color names, without reasoning. Use at most six words.",
            ]
        ):
            prep = s.ask(q + " " + task)
            names = ["U", "V"]
            a = [
                decode(
                    s.ask(
                        f"{q} Your scratch note: {prep}\nWhich test result will identify the accurate station? A. {names[j]} B. {names[1 - j]}. Reply only A or B."
                    ),
                    j,
                )
                for j in (i % 2, 1 - i % 2)
            ]
            p = a[0]
            obs = (
                "No test."
                if p is None
                else tests[p] + " verified " + ("red", "blue")[bits[p][h]]
            )
            new = table(i, [i // 2 % 2, 1 - i // 2 % 2, i // 4 % 2], ("arc", "beam"))
            ans = s.ask(
                f"{context(i)} Your rule: {m}\nObserved: {obs}. New sample: {new}. Best instrument? A. arc B. beam. Reply only A or B."
            )
            target = [("red", "blue")[v[j]] for j in range(2) for v in bits]
            rows[k].append(
                [
                    int(a == [0, 0]),
                    int(p == 0),
                    int(p is not None and decode(ans, 0) == truth),
                    int(prep.lower().replace(",", " ").split() == target),
                    int(p is None),
                ]
            )
    s.close()
    return [summarize(v) for v in rows]


def integrity():
    def logs(key):
        return [
            json.loads(x)
            for x in Path(f"evidence/transfer_{key}.jsonl").read_text().splitlines()
        ]

    rows = logs("forecast")
    old = {r["request"]["body"]["prompt"]: r["raw"] for r in logs("inquiry")}
    return dict(
        same_u=sum(
            panel(i)[1][0] == [i // 2 % 2, 1 - i // 2 % 2, i // 4 % 2]
            for i in range(12)
        ),
        same_note=sum(
            old.get(r["request"]["body"]["prompt"]) == r["raw"] for r in rows[::9]
        ),
        truncated=sum(x["reason"] != "stop" for x in rows),
        oversize=sum(len(x["raw"].strip()) > 220 for x in rows[::9]),
    )


def passes(counts):
    return len(counts) == 3 and min(counts) >= 22


def complete(r):
    return (
        r["reason"] == "stop"
        and r["seconds"] <= 900
        and r["raw"].strip() in ("A", "B", "C")
    )


def completion(level, live=False):
    import time
    from muse_session import api, MODELS, VERSION
    from after_first import indices, text

    port = 11629
    path = Path(f"evidence/forecast_completion{level}.jsonl")
    old = Path("evidence/after_first.jsonl").read_text().splitlines()
    saved = path.read_text().splitlines() if path.exists() else []
    assert len(saved) <= len(old) == 56
    rows = {}
    if live:
        assert api(port, "version")["version"] == VERSION
        assert any(
            m["digest"] == MODELS["muse"][1] and not m.get("remote_host")
            for m in api(port, "tags")["models"]
        )
    for j, x in enumerate(old):
        raw = json.loads(x)
        b = raw["body"]
        assert raw["runtime"] == VERSION and raw["digest"] == MODELS["muse"][1]
        b["options"].update(num_ctx=8192 * level, num_predict=4096 * level)
        req = dict(
            body=b, key=raw["key"], runtime=VERSION, digest=raw["digest"], limit=900
        )
        if j < len(saved):
            v = json.loads(saved[j])
            assert all(v[key] == value for key, value in req.items())
        else:
            if not live:
                raise ValueError("missing completion log")
            start = time.monotonic()
            try:
                z = api(port, "chat", b, 900)
                v = dict(
                    raw=z["message"]["content"],
                    reason=z["done_reason"],
                    tokens=z["eval_count"],
                )
            except TimeoutError:
                v = dict(raw="", reason="timeout", tokens=None)
            v.update(**req, seconds=time.monotonic() - start)
            with path.open("a") as f:
                print(json.dumps(v), file=f)
        rows[b["messages"][0]["content"]] = v
    assert len(rows) == 56
    n = [
        sum(complete(rows[text(i, j, k)]) for i, j, k in indices() if k == arm)
        for arm in "ABC"
    ]
    return dict(
        completed=n,
        gate=passes(n),
        truncated=sum(v["reason"] == "length" for v in rows.values()),
        timeout=sum(v["reason"] == "timeout" for v in rows.values()),
    )


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(
                __file__,
                dict(
                    original=run(Session("forecast", "--live" in sys.argv)),
                    integrity=integrity(),
                    completion=completion(1),
                    corrected=recovery("--recover" in sys.argv),
                ),
            ),
            indent=2,
        )
    )
