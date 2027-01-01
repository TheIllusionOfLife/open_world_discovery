"""Synthetic transitions and replay tests without live inference."""

from pathlib import Path
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import late_plateau as t
from test_revision_scope import response

EDITS = (
    ("4", "4"),
    ("3", ""),
    ("2", ""),
    ("", "3"),
    ("", "2"),
    ("5", ""),
    ("6", ""),
    ("7", ""),
)


def example(q):
    return response(q, *EDITS[int(q["key"].split("/")[-1]) - 1])


class LatePlateau(TestCase):
    def test_necessary_gates_and_strict_boundaries(self):
        for sums, novel, reason in [
            ([79], 0, "early_room"),
            ([80], 0, None),
            ([126, 79], 0, "early_room"),
            ([120, 80, 79, 79, 65], 0, "little_progress"),
            ([120, 80, 79, 79, 64], 0, None),
            ([120, 80, 63], 0, "floor"),
            ([170, 128, 128, 118, 96, 88], 1, "late_progress"),
            ([170, 128, 128, 118, 96, 90, 89], 0, "repetition"),
            ([170, 128, 128, 118, 96, 90, 89], 1, None),
            ([170, 128, 128, 118, 96, 90, 89, 89], 1, "repetition"),
            ([170, 128, 128, 118, 96, 90, 89, 89], 2, None),
        ]:
            with self.subTest(sums=sums, novel=novel):
                self.assertEqual(t.exclusion(sums, novel), reason)
        self.assertEqual(
            t.decision(["candidate", "candidate", "interrupted", "floor"]),
            dict(lower=2, upper=3, outcome="positive"),
        )
        self.assertEqual(
            t.decision(["candidate", "interrupted", "floor", "floor"]),
            dict(lower=1, upper=2, outcome="inconclusive"),
        )
        self.assertEqual(
            t.decision(["interrupted", "floor", "floor", "floor"]),
            dict(lower=0, upper=1, outcome="negative"),
        )

    def test_clean_full_paths_and_held_isolation(self):
        sent = []
        loss = t.r.loss

        def ask(q):
            j, arm, k = q["key"].split("/")
            self.assertEqual((int(j), int(k)), (len(sent) // 8, 1 + len(sent) % 8))
            self.assertEqual(arm, "start" if k == "1" else "partial")
            data = q["body"]
            self.assertEqual(
                data["options"],
                dict(
                    num_ctx=8192,
                    num_predict=4096,
                    seed=3416000 + 100 * int(j) + int(k),
                    temperature=1,
                    top_p=0.95,
                    top_k=64,
                ),
            )
            self.assertEqual(data["think"], "low")
            self.assertEqual(data["messages"][0]["content"].count("Turn "), int(k) - 1)
            sent.append(q)
            return example(q) | dict(tokens=4096)

        def sealed(pair, rows):
            if len(rows) == 160:
                self.assertEqual(len(sent), 32)
            return loss(pair, rows)

        with patch.object(t.r, "loss", side_effect=sealed):
            x = t.study(ask, development=True)
        self.assertEqual(x["lower"], 4)
        self.assertEqual(x["cost"]["tokens"], 131072)
        self.assertEqual([z["calls"] for z in x["windows"].values()], [8, 12, 12])
        for z in x["systems"]:
            self.assertEqual(z["selected"], ["2", "2"])
            self.assertEqual(z["held"], [160, 160])
            self.assertEqual((z["early_gain"], z["late_gain"], z["novel"]), (96, 0, 3))
            self.assertEqual(z["reason"], "candidate")
            self.assertEqual(z["accepted"], 4)
        self.assertEqual(x["early_count"], 4)

    def test_different_strings_must_change_predictions(self):
        def ask(q):
            j, _, k = q["key"].split("/")
            if int(k) < 6:
                return example(q)
            late = [
                ("2+0", "2*1", "2"),
                ("5", "5+0", "2"),
                ("2", "5", "6"),
                ("1", "0", "2"),
            ][int(j)]
            return response(q, late[int(k) - 6], "")

        x = t.study(ask, development=True)
        self.assertEqual(
            [z["reason"] for z in x["systems"]],
            ["repetition", "repetition", "candidate", "late_progress"],
        )
        self.assertEqual([len(z["steps"]) for z in x["systems"]], [7, 8, 8, 6])
        self.assertEqual([z["novel"] for z in x["systems"]], [0, 1, 2, 1])
        self.assertEqual(x["outcome"], "negative")

    def test_interruptions_remain_unresolved_and_are_charged(self):
        for change in [
            dict(reason="length", tokens=4096),
            dict(context=None),
            dict(inputs=None),
            dict(elapsed=900),
            dict(raw="{}"),
            dict(reason="http_500", http_status=500),
        ]:

            def ask(q):
                j, _, k = q["key"].split("/")
                if int(k) == (1, 4, 8, 9)[int(j)]:
                    return example(q) | change
                return example(q)

            x = t.study(ask, development=True)
            self.assertEqual(x["cost"]["calls"], 21)
            self.assertEqual(
                (x["outcome"], x["lower"], x["upper"]), ("inconclusive", 1, 4)
            )
            self.assertEqual(x["early_count"], 2)
            self.assertEqual(x["systems"][0]["selected"], ["0", "0"])
            self.assertEqual(x["cost"]["missing_usage"], 3 if "inputs" in change else 0)
            self.assertEqual([z["lower"] for z in x["omit"]], [1, 1, 1, 0])
        with self.assertRaisesRegex(ValueError, "budget"):
            t.study(lambda q: example(q) | dict(tokens=4097), development=True)

    def test_held_threshold_is_required_and_cannot_steer_search(self):
        loss = t.r.loss
        for v in (159, 160):

            def score(pair, panel):
                if len(panel) == 160 and pair == ["2", "2"]:
                    return [v, 0]
                return loss(pair, panel)

            with patch.object(t.r, "loss", side_effect=score):
                x = t.study(example, development=True)
            self.assertEqual(x["cost"]["calls"], 32)
            self.assertEqual(x["lower"], 4 if v == 160 else 0)

    def test_replay_cannot_substitute_calls(self):
        rows = []

        def ask(q):
            rows.append(example(q))
            return rows[-1]

        result = t.study(ask, development=True)
        with (
            TemporaryDirectory() as root,
            patch.object(t.r.f.Recorder, "send", side_effect=AssertionError),
        ):
            log = Path(root) / "cases.jsonl"

            def replay(z):
                log.write_text("".join(json.dumps(u) + "\n" for u in z))
                return t.replay(log, development=True)

            self.assertEqual(replay(rows), result)
            for z in [rows[1:], rows[:-1], rows + rows[-1:]]:
                with self.assertRaises(ValueError):
                    replay(z)

    def test_separate_eight_turn_development_check(self):
        triples = t.Random(93417).sample(list(t.product(range(-3, 4), repeat=3)), 84)
        rows = [
            (
                (a, b, c, i % 2),
                a * (b + c) - abs(c) if i % 2 == 0 else min(a * b, c - a) - b,
            )
            for i, (a, b, c) in enumerate(triples)
        ]
        log = t.r.f.Recorder(t.LOG.with_name("late_plateau_dev.jsonl"), False)
        history = []
        pair = ["0", "0"]
        scores = t.r.loss(pair, rows[20:])
        for k in range(1, 9):
            arm = "start" if k == 1 else "partial"
            q = t.r.make_request(0, arm, k, rows[:20], history, pair, scores)
            q["body"]["options"]["seed"] = 3415000 + k
            proposal, status = t.r.decode(log(q), q, pair)
            self.assertEqual(status, "ok")
            step, pair, scores = t.r.retain(
                arm, proposal, status, rows[20:], pair, scores
            )
            history.append(step)
        self.assertEqual(log.i, len(log.rows))
        best = [s["retained"] for s in history]
        self.assertEqual(best, [383, 323, 297, 292, 287, 270, 113, 101])
        self.assertEqual(t.exclusion(best[:5], 0), None)
        self.assertEqual(t.exclusion(best[:6], 1), "late_progress")

    def test_recorded_bounds_and_coverage(self):
        with patch.object(t.r.f.Recorder, "send", side_effect=AssertionError):
            x = t.replay()
        self.assertEqual(
            json.dumps(x, indent=2) + "\n", t.LOG.with_suffix(".json").read_text()
        )
        self.assertEqual((x["lower"], x["upper"], x["outcome"]), (0, 4, "inconclusive"))
        self.assertEqual(x["early_count"], 0)
        self.assertEqual([p["valid"] for p in x["systems"]], [0, 0, 0, 4])
        self.assertEqual(
            [p["steps"][-1]["status"] for p in x["systems"]], ["length"] * 4
        )
        self.assertEqual([(r["lower"], r["upper"]) for r in x["omit"]], [(0, 3)] * 4)
        self.assertEqual([w["calls"] for w in x["windows"].values()], [5, 3, 0])
        self.assertEqual(x["cost"]["tokens"], 28758)
        for j, witness in enumerate(t.LAWS):
            panels = t.panels(j)
            self.assertEqual(list(map(len, panels)), [20, 64, 160])
            self.assertEqual(len({v[:3] for p in panels for v, _ in p}), 244)
            for panel in panels:
                self.assertEqual(sum(v[3] for v, _ in panel), len(panel) // 2)
                self.assertEqual(t.r.loss(witness, panel), [0, 0])
            self.assertEqual(
                t.r.apply_edit(dict(zip(t.r.STATES, witness)), "start", ["0", "0"]),
                (list(witness), "ok"),
            )

    def test_posthoc_logical_extremes_of_interrupted_paths(self):
        """Scoring witnesses only. These are not proposals attributed to the model."""
        records = t.replay()["systems"]
        for j, record in enumerate(records):
            _, feedback, held = t.panels(j)
            zero = t.LAWS[j][0]
            # One admissible way to MISS the criterion at the first gap.
            if j < 3:
                self.assertEqual(
                    t.exclusion([sum(t.r.loss(t.LAWS[j], feedback))], 0), "floor"
                )
            else:
                # Repeating the fourth incumbent at turn five leaves gain 4 < 16.
                self.assertEqual(
                    t.exclusion([*record["best"], 221], 0), "little_progress"
                )

            # One admissible way to MEET it at the scoring level. Keep every
            # observed valid proposal. No edits to the physical call log.
            pairs = [
                step["proposal"] for step in record["steps"] if step["status"] == "ok"
            ]
            if j < 3:
                pairs = [["0", "0"], ["0", "0"]]
            incumbent = pairs[0]
            best = []
            seen = set()
            novel = 0
            for k in range(1, 9):
                if k <= len(pairs):
                    candidate = pairs[k - 1]
                else:
                    expression = zero if k == len(pairs) + 1 else str(k - 3)
                    candidate, status = t.r.apply_edit(
                        {"zero": expression, "one": ""}, "partial", incumbent
                    )
                    self.assertEqual(status, "ok")
                vector = t.predictions(candidate, feedback)
                if k > 5 and vector not in seen:
                    novel += 1
                seen.add(vector)
                loss = sum(t.r.loss(candidate, feedback))
                if k == 1 or loss < best[-1]:
                    incumbent = candidate
                best.append(sum(t.r.loss(incumbent, feedback)))
                self.assertIsNone(t.exclusion(best, novel))
            self.assertEqual(best[: record["valid"]], record["best"])
            self.assertEqual(best[1] - best[4], [96, 99, 132, 97][j])
            self.assertEqual(best[4], best[7])
            self.assertEqual(novel, 3)
            self.assertEqual(sum(t.r.loss(incumbent, held)), [346, 258, 264, 250][j])
