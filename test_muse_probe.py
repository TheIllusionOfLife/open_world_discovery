import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import muse_probe as m
import voluntary_probe as v


def reply(text, reason="stop"):
    return dict(
        message=dict(content=text),
        done_reason=reason,
        eval_count=9,
        prompt_eval_count=42,
    )


class MuseProbe(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "study.jsonl"
        stderr = contextlib.redirect_stderr(io.StringIO())
        stderr.__enter__()
        self.addCleanup(stderr.__exit__, None, None, None)

    def test_local_only_pin(self):
        model = {
            "name": "muse-glimmer-1.5:30b",
            "digest": "48d59e0e5f2db7772de3d77408f35ee67da3ee92d29a181ff4fed31e64c1e156",
        }
        for version, item in [
            ("0.22.1", model),
            ("0.40.25", model | dict(digest="other")),
            ("0.40.25", model | dict(remote_host="cloud")),
        ]:
            with patch.object(
                m.h, "api", side_effect=[dict(version=version), dict(models=[item])]
            ):
                with self.assertRaises(ValueError):
                    m.render(self.path, live=True)
        self.assertFalse(self.path.exists())

    def test_short_controls_and_full_replay(self):
        def send(port, name, body=None, limit=30):
            self.assertEqual(port, 18548)
            if name == "version":
                return {"version": "0.40.25"}
            if name == "tags":
                return {"models": [dict(name=m.TAG, digest=m.DIGEST)]}
            self.assertEqual((name, limit), ("chat", 900))
            if body["options"]["num_predict"] == 32:
                return reply("", "length")
            if "format" not in body:
                return reply("compare predictions")
            return reply(json.dumps(body["format"]["enum"][0]))

        with patch.object(m.h, "api", side_effect=send):
            result = json.loads(m.render(self.path, live=True))
        rows = self.path.read_text().splitlines()
        first = json.loads(
            (v.ROOT / "voluntary_probe.jsonl").read_text().splitlines()[0]
        )
        old = [
            json.loads(s)["request"]["body"]
            for s in (v.ROOT / "voluntary_probe.jsonl").read_text().splitlines()
        ]
        self.assertEqual(result["short"]["valid"], 0)
        self.assertEqual(result["short"]["costs"]["usage"]["short"]["length"], 12)
        self.assertEqual(result["summary"]["practice_valid"], 12)
        self.assertTrue(result["summary"]["supported"])
        self.assertEqual(len(rows), result["costs"]["calls"] + 12)
        self.assertEqual(result["positions"]["peer"]["A"], 72)
        for i, s in enumerate(rows):
            req = json.loads(s)["request"]
            b = req["body"]
            self.assertEqual(req["runtime"], "0.40.25")
            self.assertEqual(req["digest"], m.DIGEST)
            if i < 12:
                self.assertEqual(b, old[i] | {"model": m.TAG})
            else:
                self.assertEqual(
                    b["options"],
                    dict(num_ctx=8192, num_predict=4096, temperature=0, seed=1214001),
                )
                self.assertEqual(b["think"], "low")
                if i < 24:
                    self.assertEqual(b["messages"], old[i - 12]["messages"])
                    self.assertEqual(b["format"], first["request"]["body"]["format"])
        with patch.object(m.h, "api", side_effect=AssertionError):
            self.assertEqual(json.loads(m.render(self.path)), result)
            for bad in [
                rows[:-1],
                rows + [rows[0]],
                rows[:13] + [rows[12]] + rows[14:],
            ]:
                self.path.write_text("\n".join(bad) + "\n")
                with self.assertRaises(ValueError):
                    m.render(self.path)

    def test_resume_does_not_resubmit_missing_or_malformed_answers(self):
        with patch.object(
            m.h,
            "api",
            side_effect=[
                reply('"B"', "length"),
                reply("A"),
                TimeoutError(),
                reply('"C"'),
            ],
        ) as service:
            for index in range(4):
                log = m.Session(self.path, True)
                answers = [
                    log.ask("practice", str(j), v.CODES) for j in range(index + 1)
                ]
            self.assertEqual(answers, ["", "", "", "C"])
            self.assertEqual(service.call_count, 4)
            with self.assertRaises(ValueError):
                m.Session(self.path, True).ask("practice", "changed", v.CODES)
            self.assertEqual(service.call_count, 4)
        log = m.Session(self.path, False)
        self.assertEqual(
            [r["reason"] for r in log.rows], ["length", "stop", "timeout", "stop"]
        )


class RecordedComparison(unittest.TestCase):
    def test_ci_replay_uses_the_supplied_log(self):
        def cli(path):
            return subprocess.run(
                [sys.executable, "muse_probe.py", path],
                cwd=m.LOG.parent.parent,
                capture_output=True,
                text=True,
            )

        run = cli("evidence/muse_probe.jsonl")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout, m.LOG.with_suffix(".json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            incomplete = Path(folder) / "partial.jsonl"
            incomplete.write_text(m.LOG.read_text().splitlines()[0] + "\n")
            self.assertNotEqual(cli(incomplete).returncode, 0)

    def test_replay_with_the_same_public_inputs_as_448(self):
        def inputs(path):
            first = []
            practice = []
            for line in path.read_text().splitlines():
                req = json.loads(line)["request"]
                body = req["body"]
                text = body["messages"][0]["content"]
                if req["arm"] == "practice":
                    practice.append((text, body["format"]))
                if req["arm"] in v.ARMS and "Paid reading at " not in text:
                    first.append(
                        (req["arm"], text.split("\nPredict the ", 1)[1], body["format"])
                    )
            return practice, first

        practice, first = inputs(m.LOG)
        self.assertEqual((len(practice), len(first)), (12, 288))
        self.assertEqual((practice, first), inputs(v.ROOT / "voluntary_probe.jsonl"))
        with patch.object(m.h, "api", side_effect=AssertionError):
            data = m.render()
        self.assertEqual(data, m.LOG.with_suffix(".json").read_text().strip())
