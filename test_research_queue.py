"""Offline checks for the opt-in local admission client."""

from http.client import HTTPException
import json
import unittest
from unittest.mock import patch, MagicMock

from runtime_queue import client


def response(status=204, raw=b"", wait="250000000"):
    r = MagicMock(status=status)
    r.getheader.return_value = wait
    r.read.return_value = raw
    r.length = 0
    r.framed = True
    return r


class QueueTest(unittest.TestCase):
    def test_acquisition_before_service_and_separate_counters(self):
        with patch.object(client, "HTTPConnection") as connection:
            conn = connection.return_value
            obj = dict(
                done=True,
                load_duration=11,
                total_duration=41,
                prompt_eval_duration=10,
                eval_duration=20,
            )
            conn.getresponse.side_effect = [
                response(),
                response(200, json.dumps(obj).encode()),
            ]
            with client.reserve() as slot:
                conn.sock.settimeout.assert_not_called()
                result = slot.call("chat", {"model": "local"}, limit=18)
                conn.sock.settimeout.assert_called_once_with(18)
                self.assertEqual(result, obj)
                self.assertEqual(slot.timing["queue_ns"], 250000000)
                self.assertEqual(slot.timing["compute_ns"], 30)
                self.assertEqual(slot.timing["load_ns"], 11)
                self.assertEqual(slot.timing["total_ns"], 41)
                self.assertEqual(
                    conn.request.call_args_list[0].args[1], "/_research/slot"
                )
                self.assertEqual(conn.request.call_args_list[1].args[1], "/api/chat")
                conn.close.assert_not_called()
                with self.assertRaises(RuntimeError):
                    slot.call("chat", {})
            conn.close.assert_called_once()

    def test_no_model_submission_after_admission_failure(self):
        for reply in (response(503), response(wait=None), response(wait="-1")):
            with patch.object(client, "HTTPConnection") as connection:
                conn = connection.return_value
                conn.getresponse.return_value = reply
                with self.assertRaises(HTTPException), client.reserve():
                    self.fail("cannot enter without admission")
                self.assertEqual(conn.request.call_count, 1)
                conn.close.assert_called_once()

    def test_missing_compute_is_unknown_and_timeout_is_not_retried(self):
        for result in [response(200, b'{"done":true}'), TimeoutError()]:
            with patch.object(client, "HTTPConnection") as connection:
                conn = connection.return_value
                conn.getresponse.side_effect = [response(), result]
                with client.reserve() as slot:
                    if isinstance(result, Exception):
                        with self.assertRaises(TimeoutError):
                            slot.call("generate", {})
                    else:
                        slot.call("generate", {})
                    self.assertIsNone(slot.timing["compute_ns"])
                    self.assertGreaterEqual(slot.timing["service_ns"], 0)
                self.assertEqual(conn.request.call_count, 2)
                conn.close.assert_called_once()
