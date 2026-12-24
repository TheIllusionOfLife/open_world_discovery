import argparse
import json
import time
from collections import Counter
from http.client import HTTPConnection
from pathlib import Path
from statistics import median
from muse_menus import panels, avg, best, regret, LABELS
from calibration import METHODS, query_prompt

MODELS = {
    "muse": (
        "muse-glimmer-1.5:30b",
        "48d59e0e5f2db7772de3d77408f35ee67da3ee92d29a181ff4fed31e64c1e156",
        "low",
    ),
    "gemma": (
        "gemma4:26b",
        "5571076f3d70050487b26b341705799e0ab29b808164f90d20d4cf84f699d251",
        True,
    ),
}
VERSION = "0.40.25"


def request(model, prompt, budget, fmt=None, *, think=None):
    tag, _, default = MODELS[model]
    body = dict(
        model=tag,
        stream=False,
        think=default if think is None else think,
        messages=[dict(role="user", content=prompt)],
        options=dict(num_ctx=4096, num_predict=budget, temperature=0, seed=1214001),
    )
    if fmt:
        body["format"] = dict(type="string", enum=list(fmt))
    return body


def api(port, path, body=None, limit=30):
    c = HTTPConnection("127.0.0.1", port, timeout=limit)
    try:
        c.request(
            "GET" if body is None else "POST",
            "/api/" + path,
            json.dumps(body) if body else None,
            {"Content-Type": "application/json"},
        )
        r = c.getresponse()
        if r.status != 200:
            raise RuntimeError(f"local inference failed: {r.status}")
        return json.load(r)
    finally:
        c.close()


def status(raw, reason, seconds, limit, letters=LABELS):
    if reason == "timeout" or seconds > limit:
        return "timeout"
    if reason != "stop":
        return reason
    t = raw.strip()
    if not t:
        return "empty"
    return "ok" if len(t) == 1 and t in letters else "format"


class Session:
    def __init__(self, path, port, prefix):
        self.path, self.port = path, port
        source = prefix if port else path
        self.rows = iter(source.read_text().splitlines() if source else [])
        self.keys = set()
        self.out = path.open("x") if port else None
        self.ready = set()

    def ask(self, model, key, prompt, budget=512, limit=45, fmt=None, *, think=None):
        if key in self.keys:
            raise ValueError("duplicate request")
        self.keys.add(key)
        tag, digest, _ = MODELS[model]
        body = request(model, prompt, budget, fmt, think=think)
        req = dict(key=key, digest=digest, runtime=VERSION, body=body, limit=limit)
        t = next(self.rows, None)
        if t is not None:
            row = json.loads(t)
            if any(row[k] != v for k, v in req.items()):
                raise ValueError("request mismatch")
        else:
            if not self.port:
                raise ValueError("missing request")
            if tag not in self.ready:
                tags = {
                    r["name"]: r["digest"]
                    for r in api(self.port, "tags")["models"]
                    if not r.get("remote_host")
                }
                if (
                    tags[tag] != digest
                    or api(self.port, "version")["version"] != VERSION
                ):
                    raise ValueError("runtime mismatch")
                self.ready.add(tag)
            start = time.monotonic()
            try:
                z = api(self.port, "chat", body, limit)
                info = dict(
                    raw=z["message"]["content"],
                    reason=z["done_reason"],
                    tokens=[z.get("prompt_eval_count"), z.get("eval_count")],
                    load_ns=z.get("load_duration"),
                )
            except TimeoutError:
                info = dict(raw="", reason="timeout", tokens=[None, None], load_ns=None)
            row = req | info | dict(seconds=round(time.monotonic() - start, 4))
        if self.out:
            print(json.dumps(row, ensure_ascii=False), file=self.out, flush=True)
        return row

    def close(self):
        if self.out:
            self.out.close()
        if next(self.rows, None) is not None:
            raise ValueError("unexpected request")


def main(run, *, study=None):
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    p.add_argument("--port", type=int, default=18517)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--live", action="store_true")
    g.add_argument("--resume", type=Path)
    a = p.parse_args()
    s = Session(a.path, a.port if a.live or a.resume else None, a.resume)
    out = run(s)
    s.close()
    data = dict(calls=len(s.keys), result=out)
    if study:
        from study_quality import counts

        with a.path.open() as f:
            data["missing_by_log"] = {study: counts(study, map(json.loads, f))}
    print(json.dumps(data, ensure_ascii=False, indent=2))


def measure(m, z):
    state = status(z["raw"], z["reason"], z["seconds"], z["limit"], m)
    t = z["raw"].strip() if state == "ok" else None
    return dict(
        state=state,
        choice=t,
        hit=t == best(m),
        loss=round(regret(m, t), 8),
        seconds=z["seconds"],
        generated=z["tokens"][1],
    )


def summary(rs):
    valid = [r for r in rs if r["choice"]]
    return dict(
        n=len(rs),
        hits=sum(r["hit"] for r in rs),
        rate=avg(r["hit"] for r in rs),
        complete=len(valid),
        conditional=avg(r["hit"] for r in valid) if valid else None,
        wrong=sum(not r["hit"] for r in valid),
        states=Counter(r["state"] for r in rs),
        loss=avg(r["loss"] for r in rs),
        seconds=median(r["seconds"] for r in rs),
    )


def passed(t):
    return (
        t["concrete"]["rate"] >= 0.5
        and round(t["goal"]["loss"] - t["concrete"]["loss"], 7) >= 0.05
    )


def run(s):
    metrics = {}
    rows = []
    for model in MODELS:
        for i, m in enumerate(panels()["cal"]):
            keys = list(METHODS)
            for a in keys[i % 3 :] + keys[: i % 3]:
                z = s.ask(model, f"{model}/{i}/{a}", query_prompt(m, METHODS[a]))
                rows.append(dict(model=model, i=i, a=a, **measure(m, z)))
        metrics[model] = {
            a: summary([r for r in rows if r["model"] == model and r["a"] == a])
            for a in METHODS
        }
    return dict(
        metrics=metrics, passed={k: passed(v) for k, v in metrics.items()}, records=rows
    )


if __name__ == "__main__":
    main(run)
