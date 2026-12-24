"""Request-level missingness, keeping original and recovery logs separate."""

import json
from pathlib import Path

ROOT = Path(__file__).parent / "evidence"
EXTRA = {
    "transfer_atomicformat": "transfer_atomic",
    "transfer_newsite": "transfer_replicas",
    "transfer_commitment_enum": "transfer_commitment",
    "forecast_completion1": "transfer_forecast",
    "lab_retest361": "transfer_switchback",
}


def parent(name):
    return EXTRA.get(name, name.replace("lab_", "transfer_"))


def counts(name, rows):
    out = dict(
        calls=0, notes=0, length=0, timeout=0, blank=0, overlong_notes=0, other_stop=0
    )
    for r in rows:
        req = r.get("request", r)
        body = req["body"]
        raw = r["raw"].strip()
        if "prompt" in body:
            limit = 220 if "220 characters" in body["prompt"] else None
        elif name.startswith("lab_"):
            prompt = body["messages"][0]["content"]
            limit = (
                240
                if "20 words for a new task" in prompt or "max 25 words" in prompt
                else None
            )
        elif name == "after_notes":
            limit = 240
            raw = " ".join(raw.split())
        else:
            limit = None
        out["calls"] += 1
        out["notes"] += limit is not None
        if r["reason"] == "timeout" or r.get("seconds", r.get("elapsed", 0)) > req.get(
            "limit", float("inf")
        ):
            out["timeout"] += 1
        elif r["reason"] == "http_500":
            out["http_error"] = out.get("http_error", 0) + 1
        elif r["reason"] == "length":
            out["length"] += 1
        elif r["reason"] != "stop":
            out["other_stop"] += 1
        elif not raw:
            out["blank"] += 1
        elif limit and len(raw) > limit:
            out["overlong_notes"] += 1
    return out


def audit(study=None):
    logs = {}
    for pattern in ("after_*", "transfer_*", "lab_*", "forecast_completion1"):
        for path in sorted(ROOT.glob(pattern + ".jsonl")):
            if study is None or parent(path.stem) == study:
                with path.open() as f:
                    logs[path.stem] = counts(path.stem, map(json.loads, f))
    return logs


def report(file, result):
    data = result if isinstance(result, dict) else {"result": result}
    return data | {"missing_by_log": audit(Path(file).stem)}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
