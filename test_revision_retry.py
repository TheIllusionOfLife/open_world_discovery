"""End-to-end policy tests using only synthetic requests and saved records."""

from collections import Counter
from itertools import product
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import revision_retry as t
from test_formula_stall import reply
from test_revision_scope import response


def capped(q):
    return reply(q, reason="length", tokens=q["body"]["options"]["num_predict"]) | {
        "raw": ""
    }


def adverse(q):
    if q["arm"] == "start":
        return response(q)
    if q["arm"] == "brief":
        text = q["body"]["messages"][0]["content"]
        return reply(q, t.DEV[0] if "Current expression: 0." in text else "0")
    return capped(q)


class RevisionRetry(TestCase):
    def test_separate_development_probes(self):
        path = t.LOG.with_name("revision_retry_dev.jsonl")
        probes = list(map(json.loads, path.read_text().splitlines()))
        self.assertEqual(len(probes), 2)
        for j, row in enumerate(probes):
            # The standalone development probe sampled only 84 triples.
            triples = Random(88210 + j).sample(
                list(product(range(-3, 4), repeat=3)), 84
            )
            data = [
                ((a, b, c, i % 2), a * c + abs(b) if i % 2 == 0 else a + max(b, c))
                for i, (a, b, c) in enumerate(triples)
            ]
            pair = list(t.DEV)
            pair[j] = ("a*c", "a+b")[j]
            sums = t.r.loss(pair, data[20:])
            self.assertEqual(sums, ([60, 0], [0, 41])[j])
            request = t.brief(j, 2, data[:20], pair, sums, 3372000 + j)
            self.assertEqual(
                t.decode_brief(row, request, pair, sums), (list(t.DEV), "ok")
            )

    def test_targets_are_attainable_on_disjoint_panels(self):
        for j, witness in enumerate(t.LAWS):
            panels = t.panels(j)
            self.assertEqual([len(p) for p in panels], [20, 64, 160])
            self.assertEqual(len({x[:3] for p in panels for x, _ in p}), 244)
            for panel in panels:
                self.assertEqual(t.r.loss(witness, panel), [0, 0])
                self.assertEqual(sum(x[-1] for x, _ in panel), len(panel) // 2)

    def test_saved_records_and_decision(self):
        with patch.object(t.r.f.Recorder, "send", side_effect=AssertionError):
            result = t.replay()
        self.assertEqual(
            json.dumps(result, indent=2) + "\n", t.LOG.with_suffix(".json").read_text()
        )
        self.assertEqual(result["outcome"], "negative")
        self.assertEqual(result["cost"]["calls"], 39)
        self.assertEqual(result["cost"]["missing_usage"], 0)
        self.assertEqual(
            result["rescue"], dict(triggered=3, valid=0, changed=0, accepted=0)
        )
        self.assertEqual(result["single_late"], 2)
        for mode, complete, held in (("single", 2, 1357), ("reserve", 0, 1317)):
            arm = result["arms"][mode]
            self.assertEqual(arm["complete"], complete)
            self.assertEqual(arm["clean"], complete)
            self.assertEqual(arm["held"], held)
            self.assertEqual(arm["candidates"], [])
            self.assertEqual(arm["statuses"]["scope"], 2)
            self.assertEqual(arm["noop"], 6)
        self.assertEqual(
            [(d["completion"], d["held"]) for d in result["omit"]],
            [(-2, -40), (-2, -40), (-1, -254), (-1, 214)],
        )

    def test_budget_order_and_paired_first_prompts(self):
        sent = {}

        def ask(q):
            sent[q["key"]] = q["body"]
            if q["arm"] == "start":
                return response(q, t.DEV[0], "0")
            if q["arm"] == "brief":
                # Once both errors are zero the tie goes to state zero.
                k = int(q["key"].split("/")[-1])
                return reply(q, t.DEV[1 if k == 2 else 0], tokens=1024)
            return capped(q)

        s = t.study(ask, development=True)
        self.assertEqual(len(sent), 52)
        self.assertEqual(s["cost"]["calls"], 52)
        self.assertEqual(
            sum(q["options"]["num_predict"] for q in sent.values()), 147456
        )
        self.assertEqual(s["arms"]["reserve"]["cost"]["calls"], 36)
        self.assertEqual(s["arms"]["single"]["cost"]["calls"], 20)
        self.assertEqual(
            s["rescue"], dict(triggered=16, valid=16, changed=4, accepted=4)
        )
        self.assertEqual(s["outcome"], "positive")
        self.assertEqual(s["arms"]["reserve"]["held"], 0)
        self.assertEqual(s["arms"]["reserve"]["all_five"], 4)
        self.assertEqual(s["arms"]["reserve"]["clean"], 0)
        self.assertEqual(s["arms"]["reserve"]["candidates"], [])
        self.assertEqual(
            list(sent)[:7],
            [
                "0/start/1",
                "0/single/2",
                "0/reserve/2",
                "0/brief/2",
                "0/reserve/3",
                "0/brief/3",
                "0/single/3",
            ],
        )
        for j in range(4):
            self.assertEqual(
                sent[f"{j}/single/2"]["messages"], sent[f"{j}/reserve/2"]["messages"]
            )
            for k in range(2, 6):
                for arm, cap in (("single", 4096), ("reserve", 3072), ("brief", 1024)):
                    o = sent[f"{j}/{arm}/{k}"]["options"]
                    self.assertEqual(
                        o["seed"], 3373000 + 100 * j + k + 10000 * (arm == "brief")
                    )
                    self.assertEqual(o["num_predict"], cap)
            # A rescue is known only to its own policy.
            self.assertIn(t.DEV[1], sent[f"{j}/reserve/3"]["messages"][0]["content"])
            self.assertNotIn(t.DEV[1], sent[f"{j}/single/3"]["messages"][0]["content"])

    def test_only_verified_cap_stops_trigger_one_rescue(self):
        for change in [
            dict(tokens=3071),
            dict(elapsed=900),
            dict(inputs=None),
            dict(inputs=6000),
            dict(observed=[4096, 8192]),
            dict(reason="timeout"),
            dict(reason="stop", raw="{}"),
        ]:

            def ask(q):
                self.assertNotEqual(q["arm"], "brief")
                return capped(q) | change if "/reserve/" in q["key"] else capped(q)

            with self.subTest(change=change):
                s = t.study(ask, development=True)
                self.assertEqual(s["cost"]["calls"], 36)
                self.assertEqual(s["rescue"]["triggered"], 0)
        s = t.study(capped, development=True)
        self.assertEqual(s["cost"]["calls"], 52)
        self.assertEqual(s["cost"]["tokens"], 147456)
        self.assertEqual(s["rescue"]["valid"], 0)
        self.assertEqual(s["arms"]["reserve"]["complete"], 0)
        self.assertEqual(s["held_difference"], 0)
        self.assertEqual(s["outcome"], "negative")

    def test_no_retry_on_bad_edits_and_no_overspending(self):
        for tag in ("reserve", "brief", "single", "start"):

            def ask(q):
                if q["key"].split("/")[1] == tag:
                    return capped(q) | dict(
                        tokens=q["body"]["options"]["num_predict"] + 1
                    )
                return capped(q)

            with self.assertRaisesRegex(ValueError, "budget"):
                t.study(ask, development=True)

        def invalid(q):
            if q["arm"] == "brief":
                return reply(q, "d")
            return capped(q)

        s = t.study(invalid, development=True)
        self.assertEqual(s["rescue"]["valid"], 0)
        self.assertEqual(s["arms"]["reserve"]["statuses"], {"formula": 16})

    def test_fallback_is_confined_to_one_state(self):
        shown = t.panels(0, development=True)[0]
        for errors, d in (([5, 6], 1), ([6, 6], 0), ([6, 0], 0)):
            q = t.brief(0, 2, shown, ["a", "b"], errors, 3383002)
            text = q["body"]["messages"][0]["content"]
            self.assertEqual(
                text.split("a b c y\n")[1].splitlines(),
                [" ".join(map(str, (*x[:3], y))) for x, y in shown if x[3] == d],
            )
            new, why = t.decode_brief(reply(q, "c"), q, ["a", "b"], errors)
            self.assertEqual(new, ["a", "c"] if d else ["c", "b"])
            self.assertEqual(why, "ok")
            for z in (
                reply(q, "a+" * 28 + "c"),
                reply(q, "a/b"),
                reply(q) | {"raw": '{"formula":"a","formula":"b"}'},
                reply(q) | {"raw": '{"formula":"a","other":0}'},
            ):
                self.assertIsNone(t.decode_brief(z, q, ["a", "b"], errors)[0])

    def test_valid_late_call_lost_and_invalid_start_does_not_disappear(self):
        def ask(q):
            if "/single/" in q["key"]:
                return response(q, t.DEV[0], "", tokens=3800)
            return capped(q)

        s = t.study(ask, development=True)
        self.assertEqual(s["single_late"], 16)
        self.assertEqual(s["arms"]["single"]["complete"], 4)
        self.assertEqual(s["arms"]["single"]["all_five"], 0)
        self.assertEqual(s["completion_difference"], -4)
        self.assertEqual(s["outcome"], "negative")

    def test_no_opening_holdout_or_crossing_round_budgets(self):
        rows = []
        loss = t.r.loss

        def ask(q):
            rows.append(adverse(q))
            return rows[-1]

        def guard(pair, panel):
            if len(panel) == 160:
                self.assertEqual(len(rows), 52)
            return loss(pair, panel)

        with patch.object(t.r, "loss", side_effect=guard):
            result = t.study(ask, development=True)
        with (
            TemporaryDirectory() as tmp,
            patch.object(t.r.f.Recorder, "send", side_effect=AssertionError),
        ):
            path = Path(tmp) / "log.jsonl"

            def play(lines):
                path.write_text("".join(json.dumps(z) + "\n" for z in lines))
                return t.replay(path, development=True)

            self.assertEqual(play(rows), result)
            for lines in (rows[1:], rows + rows[:1], rows[:-1]):
                with self.assertRaises(ValueError):
                    play(lines)
        self.assertEqual(
            Counter(z["request"]["arm"] for z in rows),
            {"start": 4, "partial": 32, "brief": 16},
        )
