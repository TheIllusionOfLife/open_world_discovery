import json
from collections import Counter
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import gemma_horizon as h
from after_worlds import plans, score
from assay_advice import partition


class HorizonTest(unittest.TestCase):
    def test_panels(self):
        panels = h.select()
        self.assertEqual(
            [p["start"] for p in panels],
            [24, 36, 48, 60, 72, 84, 0, 12, 24, 36, 48, 60],
        )
        raw = []
        for p in panels:
            i = p["start"]
            raw.extend(r[:10] for r in partition(p["color"])[1][i : i + 12])
            rows = p["rows"]
            opt, lure, foil = p["roles"]
            first = [score(rows, (j, None, None)) for j in range(3)]
            self.assertGreater(first[lure], max(first[opt], first[foil]))
            self.assertEqual(first[opt], min(first))
            imbalance = [abs(sum(x[j] for x, _, _ in rows) - 6) for j in range(3)]
            self.assertEqual(imbalance[lure], imbalance[foil])
            values = [
                max(round(12 * score(rows, t)) for t in plans() if t[0] == j)
                for j in range(3)
            ]
            self.assertEqual(values[lure], values[foil])
            self.assertEqual(values[opt] - values[lure], 1)
            for t in plans():
                out = h.evaluate(p, t)
                self.assertEqual(out["hits"], round(12 * score(rows, t)))
                self.assertEqual(sum(out["regret"]), values[opt] - out["hits"])
                self.assertEqual(out["regret"][0], values[opt] - values[t[0]])
                self.assertEqual(out["optimal"], tuple(p["key"]) == tuple(t))
        self.assertEqual(len(set(raw)), 144)

    def test_display_and_controls(self):
        panels = h.select()
        for i, p in enumerate(panels):
            a, b = (h.display(p, i, v) for v in (0, 1))
            self.assertNotEqual(a.columns, b.columns)
            for j in range(3):
                self.assertNotEqual(a.columns.index(j), b.columns.index(j))
                self.assertNotEqual(a.codes[j], b.codes[j])
            for v, board in enumerate((a, b)):
                s = board.prompt("No advice")
                self.assertNotIn("lure", s)
                self.assertNotIn("mistakes", s)
                self.assertEqual(len(s.splitlines()), 16)
                for line, (x, y, _) in zip(
                    s.splitlines()[3:-1], p["rows"][:: 1 - 2 * v], strict=True
                ):
                    self.assertEqual(
                        list(map(int, line.split())),
                        [x[j] for j in board.columns] + [y],
                    )
                for j in range(3):
                    self.assertIn(
                        f"{'LMN'[board.columns.index(j)]}={board.codes[j]}", s
                    )
                    self.assertEqual(
                        board.choose(lambda *_: board.codes[j], "No advice"), j
                    )
                    self.assertIsNone(
                        board.choose(lambda *_: board.codes[j], "No advice", j, 1)
                    )
        for start in (0, 6):
            for v in (0, 1):
                for role in range(3):
                    counts = Counter(
                        h.display(p, i, v).codes[p["roles"][role]]
                        for i, p in enumerate(panels[start : start + 6], start)
                    )
                    self.assertEqual(counts, {"00": 2, "01": 2, "10": 2})

    def test_distinct_decisions(self):
        panels = h.select()

        def trials(p):
            best = tuple(p["key"])
            a = p["roles"][1]
            lure = max(
                (t for t in plans() if t[0] == a), key=lambda t: score(p["rows"], t)
            )
            return {
                "solo": [h.evaluate(p, lure)] * 2,
                "rule": [h.evaluate(p, best)] * 2,
            }

        data = [trials(p) for p in panels]
        self.assertTrue(h.summary(data)["signature"])
        self.assertFalse(h.summary(data)["development"])
        a, b, c = panels[0]["key"]
        data[0]["solo"] = [h.evaluate(panels[0], (a, c, c))] * 2
        self.assertTrue(h.summary(data)["development"])
        data[1]["solo"][0] = h.evaluate(panels[1], (None,))
        s = h.summary(data)
        self.assertFalse(s["development"])
        self.assertIsNone(s["signature"])
        self.assertEqual(s["valid_pairs"], 23)
        with self.assertRaises(ValueError):
            h.summary(data[:-1])

    def test_both_branches_after_wrong_start(self):
        p = h.select()[0]
        b = h.display(p, 0, 0)
        a = p["roles"][1]
        raw = iter([b.codes[a], "11", b.codes[p["roles"][0]]])
        t = h.decide(p, b, "solo", lambda *_: next(raw))
        self.assertFalse(t["valid"])
        self.assertEqual(t["tree"], [a, None, p["roles"][0]])

    def test_retry_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "raw"
            res = {
                "message": {"content": '"01"'},
                "done_reason": "stop",
                "eval_count": 3,
                "prompt_eval_count": 12,
            }
            with (
                patch.object(
                    h,
                    "api",
                    side_effect=[
                        h.StatusError(500, b""),
                        res,
                        dict(res, done_reason="length"),
                    ],
                ),
                patch.object(h.time, "sleep"),
            ):
                log = h.Record(path, True)
                self.assertEqual(log.ask("p", "solo"), "01")
                self.assertEqual(log.ask("q", "rule"), "")
            self.assertEqual(len(path.read_text().splitlines()), 3)
            replay = h.Record(path, False)
            self.assertEqual(replay.ask("p", "solo"), "01")
            with self.assertRaises(ValueError):
                replay.ask("q*", "rule")
            self.assertEqual(
                json.loads(path.read_text().splitlines()[1])["request"]["body"][
                    "options"
                ]["num_predict"],
                32,
            )


class OutputAccounting(unittest.TestCase):
    def test_excluded_code_is_not_valid_even_with_two_bits(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "log"
            ok = {"message": {"content": "00"}, "done_reason": "stop"}
            b = h.display(h.select()[0], 0, 0)
            with patch.object(h, "api", return_value=ok):
                log = h.Record(path, True)
                self.assertEqual(log.ask(b.prompt("No advice"), "solo"), "00")
                self.assertEqual(
                    log.ask(b.prompt("No advice", b.codes.index("00"), 0), "solo"), ""
                )
            self.assertEqual(log.totals["solo"]["illegal"], 1)
            self.assertEqual(log.totals["solo"]["ok"], 1)
            self.assertEqual(log.totals["solo"]["decisions"], 2)

    def test_thresholds_attainable_and_reversal_is_semantic(self):
        data = []
        for i, p in enumerate(h.select()):
            s = h.evaluate(p, p["key"])
            # All loss locations are attainable, including both branches on the optimal start.
            space = [h.evaluate(p, t) for t in plans()]
            self.assertEqual({r["diagnosis"] for r in space}, {0, 1, 2, None})
            lure = next(
                r for r in space if r["role"] == "lure" and r["regret"] == [1, 0, 0]
            )
            solo = (
                lure
                if i < 4
                else next(r for r in space if r["diagnosis"] == 1)
                if i == 4
                else s
            )
            data.append(dict(solo=[solo, solo], rule=[s, s]))
        result = h.summary(data)
        self.assertTrue(result["development"])
        self.assertTrue(result["signature"])
        self.assertEqual(result["locations"], [0, 1])
        self.assertEqual(result["excess"], 4)
        self.assertEqual(result["reduction"], 4)
        data[3]["solo"][1] = data[3]["rule"][1]
        self.assertFalse(h.summary(data)["signature"])


class RecordedChoices(unittest.TestCase):
    def test_replay(self):
        actual = h.render() + "\n"
        self.assertEqual(actual, h.LOG.with_suffix(".json").read_text())

    def test_visible_rows_reconstruct_choices(self):
        # A black-box check from prompts and final codes. No hidden roles or solver inputs.
        from itertools import product
        import re

        result = json.loads(h.LOG.with_suffix(".json").read_text())
        logs = iter(map(json.loads, h.LOG.read_text().splitlines()))

        def read(arm):
            for _ in range(3):
                r = next(logs)
                if r["reason"] != "http_500" or r["raw"] or r["elapsed"] >= 900:
                    break
            req = r["request"]
            text = req["body"]["messages"][0]["content"]
            self.assertEqual(req["arm"], arm)
            self.assertEqual("No advice" in text, arm == "solo")
            x = text.splitlines()
            options = dict(re.findall(r"([LMN])=([01]{2})", x[-1]))
            self.assertEqual(req["body"]["format"]["enum"], sorted(options.values()))
            self.assertEqual(req["runtime"], "0.22.1")
            self.assertFalse(req["body"]["think"])
            code = r["raw"].strip().removeprefix('"').removesuffix('"')
            name = next((j for j, v in options.items() if v == code), None)
            valid = r["reason"] == "stop" and r["elapsed"] < 900 and name is not None
            return x[3:-1], x[-1], "LMN".index(name) if valid else None

        for i, pair in enumerate(result["choices"]):
            for v in (0, 1):
                for arm in ("solo", "rule")[:: (-1) ** (i + v)]:
                    rows, task, first = read(arm)
                    self.assertTrue(task.startswith("Choose the first test."))
                    tree = [first]
                    if first is not None:
                        for bit in (0, 1):
                            table, task, j = read(arm)
                            self.assertEqual(rows, table)
                            self.assertIn(
                                f"First test {'LMN'[first]}, result {bit}.", task
                            )
                            tree.append(j)
                    found = pair[arm][v]
                    self.assertEqual(None not in tree, found["valid"])
                    if not found["valid"]:
                        continue
                    sample = [list(map(int, row.split())) for row in rows]

                    def hits(a, b, c):
                        bins = {}
                        for r in sample:
                            key = r[a], r[(b, c)[r[a]]]
                            bins.setdefault(key, Counter())[r[-1]] += 1
                        return sum(max(box.values()) for box in bins.values())

                    values = {
                        t: hits(*t)
                        for t in product(range(3), repeat=3)
                        if t[0] not in t[1:]
                    }
                    greedy = max(range(3), key=lambda j: hits(j, j, j))
                    best = max(values, key=values.get)
                    role = (
                        "optimal"
                        if first == best[0]
                        else "lure"
                        if first == greedy
                        else "foil"
                    )
                    self.assertEqual(found["hits"], values[tuple(tree)])
                    self.assertEqual(found["optimal"], best == tuple(tree))
                    self.assertEqual(found["role"], role)
        self.assertIsNone(next(logs, None))


class LayoutBaselines(unittest.TestCase):
    def test_fixed_rank_uses_legal_fallback(self):
        base = h.baselines()
        self.assertEqual(set(base), {"position", "code"})
        for group in base.values():
            self.assertEqual(len(group), 6)
            self.assertTrue(all(v["stable"] == 0 for v in group))
            self.assertEqual(
                sorted(v["hits"] for v in group), [225, 225, 227, 227, 230, 230]
            )
        self.assertEqual(base["code"][0]["hits"], 230)
        self.assertEqual(base["position"][0]["hits"], 225)


class Transport(unittest.TestCase):
    def test_retry_only_proven_empty_500(self):
        from unittest.mock import Mock

        for status, body, retry in [
            (500, b"", True),
            (500, b"failed", False),
            (503, b"", False),
            (200, b"oops", False),
            (200, bytes([255, 0]), False),
            (
                200,
                b'{"message":{"content":"01"},"eval_count":4,"prompt_eval_count":92}',
                False,
            ),
            (
                200,
                b'{"message":{"content":"00"},"done":false,"done_reason":"stop"}',
                False,
            ),
            (200, b'{"message":{"content":3}}', False),
        ]:
            with (
                self.subTest(status=status, body=body),
                tempfile.TemporaryDirectory() as d,
                patch.object(h, "HTTPConnection") as http,
                patch.object(h.time, "sleep"),
            ):
                f = Path(d) / "raw"
                first = Mock(status=status, verified_empty=retry)
                first.read1.side_effect = [body, b""]
                first.length = None
                ok = Mock(status=200)
                ok.length = None
                ok.read1.side_effect = [
                    b'{"message":{"content":"00"},"done_reason":"stop"}',
                    b"",
                ]
                http.return_value.getresponse.side_effect = [first, ok]
                answer = "00" if retry else ""
                for live in (True, True, False):
                    log = h.Record(f, live)
                    self.assertEqual(log.ask("p", "rule"), answer)
                    self.assertEqual(log.totals["rule"]["attempts"], 1 + retry)
                    self.assertEqual(log.totals["rule"]["http_500"], int(status == 500))
                self.assertEqual(http.call_count, 1 + retry)
                self.assertTrue(first.read1.called)
                self.assertEqual(log.rows[0]["http_status"], status)
                self.assertEqual(
                    log.rows[0]["raw"].encode("utf-8", "surrogateescape"), body
                )
                if status == 200:
                    self.assertEqual(log.rows[0]["reason"], "malformed")
                    self.assertEqual(log.totals["rule"]["other"], 1)
                if b"prompt_eval_count" in body:
                    self.assertEqual(log.totals["rule"]["tokens"], 4)
                    self.assertEqual(log.totals["rule"]["inputs"], 92)

    def test_transport_failure_is_terminal(self):
        for error in (
            ConnectionResetError(),
            RuntimeError("local inference failed: 500"),
            TimeoutError(),
        ):
            with (
                self.subTest(error=error),
                tempfile.TemporaryDirectory() as d,
                patch.object(h, "api", side_effect=error) as api,
                patch.object(h.time, "sleep"),
            ):
                f = Path(d) / "raw"
                for live in (True, True, False):
                    log = h.Record(f, live)
                    self.assertEqual(log.ask("p", "rule"), "")
                    self.assertEqual(log.totals["rule"]["attempts"], 1)
                api.assert_called_once()


class Interruptions(unittest.TestCase):
    def test_inflight_blocks_resumption(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(h, "api", side_effect=KeyboardInterrupt()) as send,
        ):
            path = Path(d) / "sample.jsonl"
            with self.assertRaises(KeyboardInterrupt):
                h.Record(path, True).ask("test", "solo")
            marker = path.with_name(path.name + ".pending")
            self.assertEqual(json.loads(marker.read_text())["request"]["arm"], "solo")
            with self.assertRaisesRegex(RuntimeError, "unresolved"):
                h.Record(path, True).ask("test", "solo")
            send.assert_called_once()

    def test_stale_live_record_cannot_repeat_completed_call(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(
                h,
                "api",
                return_value={"message": {"content": "00"}, "done_reason": "stop"},
            ) as send,
        ):
            path = Path(d) / "sample.jsonl"
            stale = h.Record(path, True)
            self.assertEqual(h.Record(path, True).ask("test", "solo"), "00")
            with self.assertRaisesRegex(RuntimeError, "changed"):
                stale.ask("test", "solo")
            self.assertEqual(h.Record(path, True).ask("test", "solo"), "00")
            send.assert_called_once()


class PartialEvidence(unittest.TestCase):
    def test_truncated_body_is_never_retried(self):
        from http.client import IncompleteRead
        from unittest.mock import Mock

        for status, partial in [
            (200, b'{"eval_count":17}'),
            (500, b""),
            (500, b"\xff"),
        ]:
            with (
                self.subTest(status=status, partial=partial),
                tempfile.TemporaryDirectory() as d,
                patch.object(h, "HTTPConnection") as http,
                patch.object(h.time, "sleep"),
            ):
                response = Mock(status=status)
                response.chunked = False
                response.read1.side_effect = IncompleteRead(partial, 32)
                http.return_value.getresponse.return_value = response
                path = Path(d) / "attempts.jsonl"
                for live in (True, True, False):
                    log = h.Record(path, live)
                    self.assertEqual(log.ask("p", "solo"), "")
                    r = log.rows[0]
                    self.assertEqual(
                        r["raw"].encode("utf-8", "surrogateescape"), partial
                    )
                    self.assertEqual(r["reason"], "incomplete")
                    self.assertEqual(r["http_status"], status)
                    self.assertEqual(
                        log.totals["solo"]["tokens"], 17 if status == 200 else 0
                    )
                http.assert_called_once()

    def test_unterminated_live_prefix_is_refused_before_dispatch(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(
                h,
                "api",
                return_value={"message": {"content": "00"}, "done_reason": "stop"},
            ) as send,
        ):
            f = Path(d) / "log"
            h.Record(f, True).ask("p", "solo")
            raw = f.read_bytes().rstrip(b"\n")
            f.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "unterminated"):
                h.Record(f, True)
            self.assertEqual(h.Record(f, False).ask("p", "solo"), "00")
            self.assertEqual(f.read_bytes(), raw)
            send.assert_called_once()


class Wire(unittest.TestCase):
    def test_http_framing_truncation(self):
        from http.client import HTTPResponse
        from unittest.mock import Mock
        from io import BytesIO

        data = b'{"eval_count":17}'
        chunk = b"Transfer-Encoding: chunked\r\n\r\n"
        for body in (
            chunk + b"20\r\n" + data,
            chunk + b"2\r\n" + data[:2] + b"\r\n20\r\n" + data[2:],
            chunk + b"11\r\n" + data + b"\r",
            b"Content-Length: 40\r\n\r\n" + data,
        ):
            with (
                self.subTest(body=body),
                tempfile.TemporaryDirectory() as d,
                patch.object(h, "HTTPConnection") as http,
            ):
                sock = Mock()
                sock.makefile.return_value = BytesIO(b"HTTP/1.1 200 OK\r\n" + body)
                response = HTTPResponse(sock)
                response.begin()
                http.return_value.getresponse.return_value = response
                for live in (True, True, False):
                    r = h.Record(Path(d) / "attempts", live)
                    self.assertEqual(r.ask("q", "rule"), "")
                    self.assertEqual(r.rows[0]["raw"].encode(), data)
                    self.assertEqual(r.rows[0]["reason"], "incomplete")
                    self.assertEqual(r.totals["rule"]["tokens"], 17)
                http.assert_called_once()

    def test_keep_prefix_on_timeout_or_reset(self):
        from unittest.mock import Mock

        for error, reason in (
            (TimeoutError(), "timeout"),
            (ConnectionResetError(), "incomplete"),
        ):
            with (
                self.subTest(error=error),
                tempfile.TemporaryDirectory() as d,
                patch.object(h, "HTTPConnection") as http,
            ):
                response = Mock(status=200, length=4, chunked=False)
                response.read1.side_effect = [b"ab", error]
                http.return_value.getresponse.return_value = response
                for live in (True, True, False):
                    log = h.Record(Path(d) / "log", live)
                    self.assertEqual(log.ask("x", "rule"), "")
                    self.assertEqual(log.rows[0]["reason"], reason)
                    self.assertEqual(log.rows[0]["raw"], "ab")
                http.assert_called_once()


class PolicyBoundaries(unittest.TestCase):
    def test_truncated_or_ambiguous_500_cannot_authorize_another_call(self):
        from http.client import HTTPResponse
        from unittest.mock import Mock
        from io import BytesIO

        for headers in (
            b"Content-Len",
            b"Content-Length: 0\r\n",
            b"Content-Length: 0\r\nContent-Length: 1\r\n\r\n",
            b"Content-Length: 0\r\nBad Line\r\n\r\n",
            b"\r\n",
        ):
            with (
                self.subTest(headers=headers),
                tempfile.TemporaryDirectory() as d,
                patch.object(h, "HTTPConnection") as http,
                patch.object(h.time, "sleep"),
            ):
                sock = Mock()
                sock.makefile.return_value = BytesIO(
                    b"HTTP/1.1 500 Failed\r\n" + headers
                )
                cls = getattr(h, "CheckedResponse", HTTPResponse)
                res = cls(sock)
                res.begin()
                http.return_value.getresponse.return_value = res
                for live in (True, True, False):
                    log = h.Record(Path(d) / "raw", live)
                    self.assertEqual(log.ask("test", "solo"), "")
                    self.assertEqual(len(log.rows), 1)
                    self.assertEqual(log.rows[0]["reason"], "incomplete")
                http.assert_called_once()

    def test_deadline_applies_to_all_fragments(self):
        from unittest.mock import Mock
        from time import sleep, monotonic

        with patch.object(h, "HTTPConnection") as http:
            response = Mock(status=200, chunked=False, length=None)
            parts = iter([b"start"] + [b"x"] * 10 + [b""])

            def slow(n):
                sleep(0.045)
                return next(parts)

            response.read1.side_effect = slow
            http.return_value.getresponse.return_value = response
            start = monotonic()
            with self.assertRaises(h.StatusError) as caught:
                h.api(h.PORT, "chat", {}, 0.15)
            self.assertIsInstance(caught.exception.__cause__, TimeoutError)
            self.assertTrue(caught.exception.payload.startswith(b"start"))
            self.assertLess(len(caught.exception.payload), 15)
            self.assertLess(monotonic() - start, 0.4)

    def test_verified_empty_response_requires_complete_headers(self):
        from unittest.mock import Mock
        from io import BytesIO

        sock = Mock()
        sock.makefile.return_value = BytesIO(
            b"HTTP/1.1 500 Failed\r\nContent-Length: 0\r\n\r\n"
        )
        response = h.CheckedResponse(sock)
        response.begin()
        self.assertTrue(response.verified_empty)
        response.close()


class FinishedResponses(unittest.TestCase):
    def test_validate_framing_even_for_valid_json(self):
        from unittest.mock import Mock
        from io import BytesIO

        data = b'{"message":{"content":"01"},"done_reason":"stop","eval_count":4}'
        size = f"{len(data):x}".encode()
        chunk = b"Transfer-Encoding: chunked\r\n\r\n" + size + b"\r\n" + data
        length = f"Content-Length: {len(data)}\r\n".encode()
        for body, valid in [
            (chunk + b"\r\n0\r\n", False),
            (chunk + b"\r\n0\r\n\r\n", True),
            (chunk + b"zz0\r\n\r\n", False),
            (chunk + b"\r\n0\r\nX-Trace: 8\r\n", False),
            (length + length + b"\r\n" + data, False),
            (length + b"\r\n" + data, True),
        ]:
            with (
                self.subTest(body=body),
                tempfile.TemporaryDirectory() as d,
                patch.object(h, "HTTPConnection") as http,
            ):
                sock = Mock()
                sock.makefile.return_value = BytesIO(b"HTTP/1.1 200 OK\r\n" + body)
                res = h.CheckedResponse(sock)
                res.begin()
                http.return_value.getresponse.return_value = res
                for live in (True, True, False):
                    log = h.Record(Path(d) / "raw", live)
                    self.assertEqual(log.ask("p", "solo"), "01" if valid else "")
                    self.assertEqual(
                        log.rows[0]["reason"], "stop" if valid else "incomplete"
                    )
                    self.assertEqual(log.totals["solo"]["tokens"], 4)
                    if not valid:
                        self.assertEqual(log.rows[0]["raw"].encode(), data)
                http.assert_called_once()


class MissingPairs(unittest.TestCase):
    def test_missing_rule_branch_never_suggests_a_lure_repair(self):
        data = []
        for p in h.select():
            lure = next(h.evaluate(p, t) for t in plans() if t[0] == p["roles"][1])
            data.append(dict(solo=[lure, lure], rule=[lure, lure]))
        self.assertEqual(h.summary(data)["reduction"], 0)
        data[0]["rule"][0] = h.evaluate(h.select()[0], (0, None, 1))
        outcome = h.summary(data)
        self.assertEqual(
            outcome,
            dict(signature=None, development=False, valid_pairs=23, paired_pp=0),
        )
        for r in data:
            r["rule"] = [{"valid": False}] * 2
        self.assertEqual(
            h.summary(data),
            dict(signature=None, development=False, valid_pairs=0, paired_pp=None),
        )
