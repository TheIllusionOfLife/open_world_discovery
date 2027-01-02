"""One fresh execution of the fixed post-gain study with local admission."""

import argparse
from hashlib import sha256
import json

import post_gain_resistance as study
from runtime_queue import client

LOG = study.LOG.with_name("post_gain_check.jsonl")
CLOCKS = (
    "queue_ns",
    "admission_ns",
    "service_ns",
    "total_ns",
    "load_ns",
    "prompt_ns",
    "generation_ns",
    "compute_ns",
)


class QueuedRecorder(study.f.Recorder):
    def send(self, req, *, port):
        if port != 11434 or req["limit"] != 900:
            raise ValueError("unexpected local service or deadline")
        with client.reserve() as slot:
            # The runtime or a mutable tag can change during the wait.
            self.check_pin()
            self.slot = slot
            slot.conn.response_class = study.f.b.h.CheckedResponse
            # Start the model monitor and the original call clock only now.
            # Keep the connection until the final context sample is recorded.
            super().send(req, port=port)

    def _chat(self, port, body):
        return self.slot.call("chat", body, limit=900)

    def _record_attempt(self, row):
        for key, field in (("eval_count", "tokens"), ("prompt_eval_count", "inputs")):
            if key in self.slot.counts:
                row[field] = self.slot.counts[key]
        row["timing"] = self.slot.timing.copy()
        super()._record_attempt(row)

    def __call__(self, req):
        row = super().__call__(req)
        t = row.get("timing")
        if (
            not isinstance(t, dict)
            or t.keys() != set(CLOCKS)
            or any(
                (type(t[k]) is not int or t[k] < 0)
                for k in CLOCKS
                if k in CLOCKS[:3] or t[k] is not None
            )
        ):
            raise ValueError("invalid timing at " + req["key"])
        prompt, gen = t["prompt_ns"], t["generation_ns"]
        compute = None if prompt is None or gen is None else prompt + gen
        if (
            t["compute_ns"] != compute
            or not t["queue_ns"] <= t["admission_ns"] < 3600 * 10**9
            or not -0.000051 <= row["elapsed"] - t["service_ns"] / 1e9 < 1
        ):
            raise ValueError("inconsistent timing at " + req["key"])
        return row


def totals(rows):
    out = dict(calls=len(rows))
    for k in CLOCKS:
        values = [row["timing"][k] for row in rows]
        out[k] = None if None in values else sum(values)
    return out


def replay(path=LOG, *, live=False, fixture=False):
    if path.with_name(path.name + ".pending").exists():
        raise RuntimeError("unresolved attempt")
    if live:
        raise RuntimeError("collection closed, replay existing data only")
    log = QueuedRecorder(path, False)
    result = study.study(log, fixture=fixture)
    if log.i != len(log.rows):
        raise ValueError("unexpected extra responses")
    timing = {"all": totals(log.rows)}
    for stage in ("dev", "test"):
        rows = [x for x in log.rows if x["request"]["stage"] == stage]
        timing[stage] = {
            arm: totals([x for x in rows if x["request"]["arm"] == arm])
            for arm in ("prefix", *study.ARMS)
        }
    return result | dict(timing=timing)


def verify_result(path, result):
    data = path.with_suffix(".json").read_bytes()
    if data != (json.dumps(result, indent=2) + "\n").encode():
        raise ValueError("replay mismatch " + path.name)
    return dict(
        log=path.name,
        log_sha256=sha256(path.read_bytes()).hexdigest(),
        result_sha256=sha256(data).hexdigest(),
        outcome=result["outcome"],
        dev_passed=result["passed"],
        test_calls=result["test_calls"],
        cost=result["cost"],
    )


def receipt():
    """Verify both saved decisions independently. Only the fresh test can count."""
    first = study.replay()
    fresh = replay()
    test = fresh["test"]
    incident = LOG.with_name("post_gain_cancelled.json").read_bytes()
    return dict(
        revalidation=verify_result(LOG, fresh),
        laws=None
        if test is None
        else [
            dict(
                j=x["j"],
                best=x["prefix"]["best"],
                held=x["prefix"]["held"],
                reason=x["reason"],
            )
            for x in test["systems"]
        ],
        bounds=None if test is None else [test["lower"], test["upper"]],
        conditional=None if test is None else test["conditional"],
        timing=fresh["timing"]["all"],
        original=verify_result(study.LOG, first),
        post_collection_incident_sha256=sha256(incident).hexdigest(),
        physical_calls_including_incident=first["cost"]["calls"]
        + fresh["cost"]["calls"]
        + 1,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(replay(), indent=2))
