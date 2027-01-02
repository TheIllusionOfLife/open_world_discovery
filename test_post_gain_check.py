"""Transport and cost checks on a separate synthetic panel."""

from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock, patch

import brief_exchange
import post_gain_check as c
import post_gain_resistance as p
from test_post_gain_resistance import scripted


def clock(**changes):
    return (
        dict(
            queue_ns=1000 * 10**9,
            admission_ns=1000 * 10**9 + 100,
            service_ns=10**9,
            total_ns=900000000,
            load_ns=100000000,
            prompt_ns=200000000,
            generation_ns=600000000,
            compute_ns=800000000,
        )
        | changes
    )


class Revalidation(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "trial.jsonl"

    def test_wait_over_900_does_not_consume_the_call_deadline(self):
        for failed in (False, True):
            with self.subTest(failed=failed):
                path = self.path.with_name(str(failed))
                slot = MagicMock()
                slot.timing = clock(
                    service_ns=0,
                    total_ns=None,
                    load_ns=None,
                    prompt_ns=None,
                    generation_ns=None,
                    compute_ns=None,
                )
                if failed:
                    slot.call.side_effect = TimeoutError
                else:
                    slot.call.return_value = dict(
                        message=dict(content='{"formula":"0"}'),
                        done_reason="stop",
                        eval_count=51,
                        prompt_eval_count=201,
                    )
                checks = []

                @contextmanager
                def admission():
                    self.assertFalse(Path(str(path) + ".pending").exists())
                    checks.append("admit")
                    yield slot
                    checks.append("release")

                def resident():
                    checks.append("check")
                    return 8192

                req = p.ridge.request("dev", 0, 1, [], [])
                log = c.QueuedRecorder(path, True)
                with (
                    patch.object(c.client, "reserve", admission),
                    patch.object(log, "check_pin"),
                    patch.object(brief_exchange, "resident", resident),
                ):
                    log.send(req, port=11434)
                self.assertEqual(checks, ["admit", "check", "release"])
                slot.call.assert_called_once_with("chat", req["body"], limit=900)
                row = json.loads(path.read_text())
                self.assertEqual(row["timing"], slot.timing)
                self.assertLess(row["elapsed"], 2)
                self.assertEqual(
                    p.ridge.decode(row, req)[1], "timeout" if failed else "ok"
                )
                self.assertFalse(log.marker.exists())

    def test_no_submission_no_attempt(self):
        log = c.QueuedRecorder(self.path, True)
        with (
            patch.object(c.client, "reserve", side_effect=TimeoutError),
            self.assertRaises(TimeoutError),
        ):
            log.send(p.ridge.request("dev", 0, 1, [], []), port=11434)
        self.assertFalse(self.path.exists())
        self.assertFalse(log.marker.exists())

    def test_costs_are_disjoint_per_arm_and_digest_includes_timing(self):
        rows = []

        def ask(q):
            rows.append(scripted(q) | dict(timing=clock()))
            return rows[-1]

        expected = p.study(ask, fixture=True)

        def write():
            self.path.write_text("".join(json.dumps(row) + "\n" for row in rows))

        write()
        with patch.object(c.client, "reserve", side_effect=AssertionError):
            x = c.replay(self.path, fixture=True)
        times = x.pop("timing")
        self.assertEqual(x, expected)
        self.assertEqual(times["all"]["queue_ns"], 70000 * 10**9)
        self.assertEqual(times["all"]["service_ns"], 70 * 10**9)
        self.assertEqual(times["test"]["continue"]["compute_ns"], 12 * 800000000)
        self.assertEqual(times["dev"]["prefix"]["load_ns"], 8 * 100000000)
        rows[0]["timing"]["queue_ns"] -= 1
        write()
        with self.assertRaisesRegex(ValueError, "request drift"):
            c.replay(self.path, fixture=True)
        with self.assertRaisesRegex(RuntimeError, "existing"):
            c.replay(self.path, live=True)
        Path(str(self.path) + ".pending").touch()
        with self.assertRaisesRegex(RuntimeError, "unresolved"):
            c.replay(self.path)

    def test_timeout_cost_remains_unknown_and_excludes_test(self):
        def write(**changes):
            def ask(q):
                row = scripted(q) | dict(
                    reason="timeout",
                    raw="",
                    inputs=None,
                    tokens=None,
                    timing=clock(prompt_ns=None, compute_ns=None) | changes,
                )
                self.path.write_text(json.dumps(row) + "\n")
                return row

            p.study(ask, fixture=True)

        write()
        x = c.replay(self.path, fixture=True)
        self.assertIsNone(x["test"])
        self.assertIsNone(x["timing"]["all"]["compute_ns"])
        self.assertEqual(x["timing"]["all"]["calls"], 1)
        for bad in (
            {"service_ns": 10**10},
            {"total_ns": True},
            {"generation_ns": -1},
            {"compute_ns": 0},
            {"admission_ns": 1},
        ):
            write(**bad)
            with self.assertRaisesRegex(ValueError, "timing"):
                c.replay(self.path, fixture=True)

    def test_default_cli_checks_both_saved_executions(self):
        import runpy
        import sys
        from contextlib import redirect_stdout
        from io import StringIO

        with (
            patch.object(c, "receipt", return_value={"both": True}),
            patch.object(sys, "argv", ["post_gain_resistance.py"]),
            redirect_stdout(StringIO()) as output,
        ):
            runpy.run_path("post_gain_resistance.py", run_name="__main__")
        self.assertEqual(json.loads(output.getvalue()), {"both": True})
        with self.assertRaisesRegex(ValueError, "replay mismatch"):
            c.verify_result(p.LOG, {"drift": True})

    def test_failed_delivery_still_charges_tokens_and_checks_the_cap(self):
        from test_research_queue import response

        req = p.ridge.request("dev", 0, 1, [], [])
        for status, framed, done in (
            (500, True, True),
            (200, False, True),
            (200, True, False),
        ):
            data = json.dumps(
                dict(
                    done=done,
                    prompt_eval_count=400,
                    eval_count=4097,
                    message=dict(content="discard"),
                )
            ).encode()
            result = response(status, data, wait="0")
            result.framed = framed
            log = c.QueuedRecorder(self.path.with_name(f"{status}-{framed}"), True)
            with (
                patch.object(c.client, "HTTPConnection") as conn,
                patch.object(log, "check_pin"),
                patch.object(brief_exchange, "resident", return_value=8192),
            ):
                conn.return_value.getresponse.side_effect = [response(wait="0"), result]
                log.send(req, port=11434)
                row = log(req)
                self.assertNotEqual(row["reason"], "stop")
                self.assertEqual(
                    (row["raw"], row.get("inputs"), row.get("tokens")), ("", 400, 4097)
                )
                self.assertEqual(conn.return_value.request.call_count, 2)
                self.assertNotIn("discard", log.path.read_text())
                with self.assertRaisesRegex(ValueError, "generation budget"):
                    p.charge(lambda _: row, req, {})

    def test_changed_tag_while_queued_cannot_submit(self):
        model = p.f.b
        present = dict(version=model.VERSION)
        before = dict(models=[dict(name=model.MODEL, digest=model.DIGEST)])
        changed = dict(models=[dict(name=model.MODEL, digest="other")])
        slot = MagicMock()
        slot.timing = clock()
        log = c.QueuedRecorder(self.path, True)
        with (
            patch.object(
                model.h, "api", side_effect=[present, before, present, changed]
            ),
            patch.object(c.client, "reserve") as reserve,
            patch.object(brief_exchange, "resident", return_value=None),
        ):
            reserve.return_value.__enter__.return_value = slot
            with self.assertRaisesRegex(ValueError, "unexpected local model"):
                log(p.ridge.request("dev", 0, 1, [], []))
            reserve.return_value.__exit__.assert_called_once()
            slot.call.assert_not_called()
            self.assertFalse(log.marker.exists())
            self.assertFalse(self.path.exists())

    def test_completed_commands_cannot_open_a_fresh_budget(self):
        from contextlib import redirect_stderr
        from io import StringIO
        import sys
        import runpy

        # Block the network for the entire test, including the Python entry points.
        self.enterContext(
            patch(
                "socket.socket.connect", side_effect=AssertionError("network disabled")
            )
        )
        self.enterContext(
            patch.object(
                p.f.b.h, "api", side_effect=AssertionError("inference preflight")
            )
        )
        self.enterContext(
            patch.object(
                p.f.Recorder, "send", side_effect=AssertionError("extra submission")
            )
        )
        self.enterContext(
            patch.object(
                c.client, "reserve", side_effect=AssertionError("extra reservation")
            )
        )
        for script in ("post_gain_resistance.py", "post_gain_check.py"):
            args = [script, "--live"]
            if script == "post_gain_resistance.py":
                args += ["--log", str(self.path)]
            with (
                self.subTest(script=script),
                patch.object(sys, "argv", args),
                redirect_stderr(StringIO()),
                self.assertRaises(SystemExit),
            ):
                runpy.run_path(script, run_name="__main__")
            self.assertFalse(self.path.exists())
        for module in (p, c):
            with (
                self.subTest(module=module.__name__),
                self.assertRaisesRegex(RuntimeError, "closed"),
                patch.object(module, "LOG", self.path),
            ):
                module.replay(self.path, live=True)

    def test_replay_enforces_admission_deadline_even_on_the_last_probe(self):
        rows = []

        def ask(q):
            rows.append(scripted(q) | dict(timing=clock()))
            return rows[-1]

        p.study(ask, fixture=True)
        self.assertEqual(rows[-1]["request"]["key"], "test/3/continue/3")
        limit = 3600 * 10**9
        for admission in (limit - 1, limit, limit + 1):
            rows[-1]["timing"]["admission_ns"] = admission
            self.path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            with self.subTest(admission=admission):
                if admission >= limit:
                    with self.assertRaisesRegex(ValueError, "timing"):
                        c.replay(self.path, fixture=True)
                else:
                    self.assertEqual(
                        c.replay(self.path, fixture=True)["cost"]["calls"], 70
                    )
