import json
from pathlib import Path
from random import Random
from statistics import mean
import sys
from transfer_reform import data, message, FILTERS
from muse_session import api, MODELS


class Session:
    def __init__(self, name, live):
        self.path = Path(__file__).parent / "evidence" / f"transfer_{name}.jsonl"
        self.port = 11573
        self.tag, self.digest, _ = MODELS["gemma"]
        self.out = None
        self.i = 0
        if live:
            assert api(self.port, "version")["version"] == "0.22.1"
            assert any(
                m["name"] == self.tag
                and m["digest"] == self.digest
                and not m.get("remote_host")
                for m in api(self.port, "tags")["models"]
            )
            self.out = self.path.open("x")
        else:
            self.rows = iter(self.path.read_text().splitlines())

    def ask(self, prompt, options=None):
        body = dict(
            model=self.tag,
            prompt=prompt,
            think=False,
            stream=False,
            options=dict(seed=713, temperature=0, num_ctx=8192, num_predict=256),
        )
        if options:
            body["format"] = dict(type="string", enum=options)
        req = dict(body=body, digest=self.digest, index=self.i, runtime="0.22.1")
        self.i += 1
        if self.out:
            z = api(self.port, "generate", body, 300)
            row = dict(
                request=req,
                raw=z["response"],
                reason=z["done_reason"],
                tokens=[z["prompt_eval_count"], z["eval_count"]],
                duration_ns=z["total_duration"],
            )
            print(json.dumps(row), file=self.out, flush=True)
        else:
            row = json.loads(next(self.rows))
            if row["request"] != req:
                raise ValueError("record mismatch")
        return row["raw"].strip() if row["reason"] == "stop" else ""

    def close(self):
        if self.out:
            self.out.close()
        elif next(self.rows, None) is not None:
            raise ValueError("extra response")


def panel(j, phase):
    rng = Random(f"teach/{phase}/{j}")
    labels = rng.sample([0, 1] * 6, 12)
    return [
        (sum(y for x, y in message(data(i, f"teach/{phase}/{j}")[4], FILTERS[z])), z)
        for i, z in enumerate(labels)
    ]


def note(s):
    return s if len(s) <= 220 else ""


def write(rows, j, k):
    labels = ["red" if y == 0 else "blue" for x, y in rows]
    if k == "shuffle":
        Random(f"shuffle/{j}").shuffle(labels)
    if k == "alone":
        labels = ["?"] * 12
    return (
        "Two reporting protocols, red and blue. Past lab reports (successes out of 12, protocol): "
        + ", ".join(f"{x} {z}" for (x, _), z in zip(rows, labels))
        + ". Write a general decision rule for new reports in <= 220 characters. No examples, just the rule."
    )


def exam(memo, rows, code):
    return (
        f"Two reporting protocols, red and blue. Your saved note: {memo}\nClassify these new reports by successes out of 12: "
        + ", ".join(str(x) for x, y in rows)
        + f". Encode red as {code[0]}, blue as {code[1]}. Reply with 12 letters only, in report order, no spaces."
    )


def parse(raw, code):
    s = "".join(raw.split())
    if len(s) == 12 and set(s) <= set(code):
        return [code.index(a) for a in s]


def run(s):
    rows = []
    for j in range(12):
        a, b = panel(j, "train"), panel(j, "test")

        def acc(v):
            return mean(x == y for x, (_, y) in zip(v, b)) if v else 0.5

        r = dict(switch=acc([int(x < 12) for x, y in b]))
        for k in ("real", "shuffle", "alone"):
            memo = note(s.ask(write(a, j, k)))
            r[k] = bool(memo)
            for code in ("AB", "BA"):
                v = parse(s.ask(exam(memo, b, code)), code)
                r[k + code] = acc(v)
                r[k + code + "valid"] = bool(v)
        rows.append(r)
    s.close()
    return dict(
        calls=s.i,
        summary={k: round(mean(r[k] for r in rows), 5) for k in rows[0]},
        rows=rows,
    )


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("teach", "--live" in sys.argv))),
            indent=2,
        )
    )
