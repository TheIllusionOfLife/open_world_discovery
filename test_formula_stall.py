from pathlib import Path
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import formula_stall as f


def reply(req, expr="0", **changes):
    return (
        dict(
            request=req,
            elapsed=1.0,
            raw=json.dumps({"formula": expr}),
            reason="stop",
            samples=2,
            observed=[8192],
            after=None,
            context=8192,
            inputs=401,
            tokens=113,
        )
        | changes
    )


class FormulaStall(TestCase):
    def test_restricted_arithmetic(self):
        x = (-2, -1, 0, 1)
        self.assertEqual(f.evaluate("abs(a-b)*c+d", x), 1)
        self.assertEqual(f.evaluate("max(a,b,c,d)-min(a,b,c,d)", x), 3)
        self.assertEqual(f.evaluate("-(-a)+2*+b", x), -4)
        for expr in [
            "a/b",
            "a**2",
            "a<3",
            "10",
            "1.0",
            "True",
            "a if b else c",
            "y=a",
            "min(a)",
            "abs(a,b)",
            "a.real",
            "a[0]",
            "f(a)",
            "a #a",
            "a" * 121,
        ]:
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                f.evaluate(expr, x)

    def test_development_witness_and_disjoint_panels(self):
        for j in range(6):
            w = f.world(j, development=True)
            self.assertEqual(
                [len(d) for d in (w.visible, w.feedback, w.held)], [24, 64, 160]
            )
            self.assertEqual(len({x for x, y in w.visible + w.feedback + w.held}), 248)
            self.assertEqual(f.error(w.witness, w.visible + w.feedback + w.held), 0)
            self.assertGreaterEqual(f.error("0", w.feedback), 64)

    def test_integer_boundaries_and_earliest_tie(self):
        self.assertEqual(f.best([("a", 71), ("b", 71)]), ("a", 71))
        self.assertEqual(f.exclusion([90, 71, 70, 65, 64]), None)
        self.assertEqual(f.exclusion([90, 72, 64]), "moving")
        self.assertEqual(f.exclusion([63]), "low_room")
        self.assertTrue(f.recovered(16, 0))
        self.assertTrue(f.recovered(0, 40))
        self.assertFalse(f.recovered(15, 39))

    def test_record_failures_are_not_flatness(self):
        q = f.request(1, "start", 2, [], [])
        self.assertEqual(f.decode(reply(q), q), ("0", "ok"))
        for change in [
            dict(reason="length"),
            dict(raw="bad"),
            dict(context=None),
            dict(observed=[4096, 8192]),
            dict(inputs=8000, tokens=400),
            dict(tokens=None),
            dict(elapsed=901),
            dict(raw='{"formula":"1/0"}'),
        ]:
            self.assertIsNone(f.decode(reply(q, **change), q)[0])
        with self.assertRaises(ValueError):
            f.decode(reply(q), q | dict(key="wrong"))

    def test_unexpected_stop_reason_cannot_signal_success(self):
        def ask(q):
            if q["key"] == "0/start/1":
                return reply(q, reason="ok")
            return reply(q, f.world(int(q["key"][0]), development=True).witness)

        s = f.study(ask, development=True)
        self.assertEqual(s["unresolved"], [0])
        self.assertEqual(s["calls"], 6)
        self.assertEqual(s["costs"]["start"]["tokens"], 6 * 113)
        self.assertEqual(s["counts"]["low_room"], 5)
        self.assertEqual(s["runs"][0]["start"]["failure"], "unexpected_completion")

    def test_full_tree_preserves_fork_history_and_budget(self):
        sent = {}

        def ask(q):
            sent[q["key"]] = q["body"]
            return reply(q)

        s = f.study(ask, development=True)
        self.assertEqual(s["outcome"], "positive")
        self.assertEqual(s["persistent"], list(range(6)))
        self.assertEqual(s["calls"], 66)
        self.assertEqual(s["costs"]["reset"]["tokens"], 18 * 113)
        self.assertEqual(s["drop_family"], [4, 4, 4])
        start = sent["0/start/1"]
        self.assertEqual(start["messages"], sent["0/reset/1"]["messages"])
        self.assertNotEqual(start["messages"], sent["0/continue/1"]["messages"])
        self.assertEqual(sent["0/reset/1"]["options"], sent["0/continue/1"]["options"])
        self.assertEqual(sent["0/reset/1"]["options"]["seed"], 1214007)
        self.assertNotIn("witness", json.dumps(start))
        self.assertEqual(len(sent), 66)

    def test_recovery_by_either_branch_excludes_the_task(self):
        def ask(q):
            j, arm, _ = q["key"].split("/")
            w = f.world(int(j), development=True)
            return reply(
                q, w.witness if arm == ("reset" if int(j) % 2 else "continue") else "0"
            )

        s = f.study(ask, development=True)
        self.assertEqual(s["outcome"], "negative")
        self.assertEqual(s["persistent"], [])
        self.assertEqual(s["local"], list(range(6)))
        self.assertEqual(s["unresolved"], [])

    def test_invalid_responses_and_known_exclusions(self):
        def ask(q):
            j, arm, k = q["key"].split("/")
            if int(j) < 2:
                return reply(q)
            if arm == "continue" and k == "1" and j == "2":
                return reply(q, f.world(2, development=True).witness)
            return (
                reply(q, reason="length")
                if k == "2" and arm == "continue"
                else reply(q)
            )

        s = f.study(ask, development=True)
        self.assertEqual(s["persistent"], [0, 1])
        self.assertEqual(s["unresolved"], [3, 4, 5])
        self.assertEqual(s["outcome"], "inconclusive")
        self.assertEqual(s["calls"], 62)
        self.assertEqual(
            f.study(lambda q: reply(q, reason="length"), development=True)[
                "unresolved"
            ],
            list(range(6)),
        )

    def test_exact_first_turn_ends_task(self):
        s = f.study(
            lambda q: reply(q, f.world(int(q["key"][0]), development=True).witness),
            development=True,
        )
        self.assertEqual(s["calls"], 6)
        self.assertEqual(s["local"], [])
        self.assertEqual(s["outcome"], "negative")

    def test_replay_checks_completeness_and_request_identity(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "log.jsonl"
            rows = []

            def ask(q):
                rows.append(reply(q))
                return rows[-1]

            s = f.study(ask, development=True)

            def replay(records):
                path.write_text("".join(json.dumps(r) + "\n" for r in records))
                with patch.object(f.Recorder, "send", side_effect=AssertionError):
                    return f.replay(path, development=True)

            self.assertEqual(replay(rows), s)
            for invalid in (rows[:-1], rows + rows[:1], rows[::-1]):
                with self.assertRaises(ValueError):
                    replay(invalid)

    def test_registered_replay(self):
        with patch.object(f.Recorder, "send", side_effect=AssertionError):
            s = f.replay()
        self.assertEqual(
            json.dumps(s, indent=2) + "\n", f.LOG.with_suffix(".json").read_text()
        )
        self.assertEqual(s["calls"], 9)
        self.assertEqual(s["unresolved"], [])
        self.assertEqual(s["counts"], {"low_room": 6})
        self.assertEqual(
            [min(e for _, e in a["start"]["trials"]) for a in s["runs"]],
            [57, 0, 20, 46, 0, 0],
        )

    def test_failed_payload_is_redacted_but_attempt_is_counted(self):
        payload = b'{"message":{"thinking":"MUST_BE_REDACTED"},"eval_count":7,"prompt_eval_count":12}'
        for status, incomplete, reason in (
            (200, True, "incomplete"),
            (200, False, "malformed"),
            (503, False, "http_503"),
        ):
            with (
                self.subTest(reason=reason),
                TemporaryDirectory() as tmp,
                patch(
                    "formula_stall.b.h.api",
                    side_effect=f.b.h.StatusError(
                        status, payload, incomplete=incomplete
                    ),
                ),
                patch("brief_exchange.resident", return_value=8192),
            ):
                path = Path(tmp) / "attempt.jsonl"
                rec = f.Recorder(path, True)
                req = f.request(0, "start", 1, [], [])
                rec.send(req, port=f.b.PORT)
                self.assertFalse("MUST_BE_REDACTED" in path.read_text())
                self.assertEqual(len(rec.rows), 1)
                row = json.loads(path.read_text())
                self.assertEqual(row["raw"], "")
                self.assertEqual(row["http_status"], status)
                self.assertEqual(f.decode(row, req), (None, reason))
                self.assertEqual((row["tokens"], row["inputs"]), (7, 12))

    def test_new_live_log_directory(self):
        ids = iter(range(6))

        def fixture(port, route, *args):
            if route == "version":
                return {"version": f.b.VERSION}
            if route == "tags":
                return {"models": [{"name": f.b.MODEL, "digest": f.b.DIGEST}]}
            self.assertEqual(route, "chat")
            expr = f.world(next(ids), development=True).witness
            return dict(
                message={"content": json.dumps({"formula": expr})},
                done_reason="stop",
                eval_count=100,
                prompt_eval_count=400,
            )

        with (
            TemporaryDirectory() as tmp,
            patch("formula_stall.b.h.api", side_effect=fixture),
            patch("brief_exchange.resident", return_value=8192),
        ):
            path = Path(tmp) / "runs" / "fresh" / "attempts.jsonl"
            self.assertFalse(path.parent.exists())
            result = f.replay(path, live=True, development=True)
            self.assertEqual(result["calls"], 6)
            self.assertEqual(
                json.loads(path.read_text().splitlines()[0])["request"]["key"],
                "0/start/1",
            )
            self.assertFalse(path.with_name("attempts.jsonl.pending").exists())
            self.assertEqual(f.replay(path, development=True), result)
