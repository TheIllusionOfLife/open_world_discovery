import unittest
import claim_check as m


class Study(unittest.TestCase):
    def test_dev(self):
        self.assertEqual([p["start"] for p in m.cases()], list(range(588, 721, 12)))
        from collections import Counter

        self.assertEqual(
            set(
                Counter(
                    (m.truth(p)[0], m.labels(i, "coded")[0])
                    for i, p in enumerate(m.cases())
                ).values()
            ),
            {3},
        )

    def test_hidden(self):
        self.assertEqual(
            m.decode(
                {"reason": "stop", "raw": '"agree"', "elapsed": 2},
                ("agree", "disagree"),
            ),
            True,
        )
        for reason, raw in (
            ("stop", "agree"),
            ("length", '"agree"'),
            ("stop", "1"),
            ("stop", '"00"'),
        ):
            self.assertIsNone(
                m.decode(dict(reason=reason, raw=raw, elapsed=2), ("agree", "disagree"))
            )

    def test_budget(self):
        calls = []

        def fixed(p, a, ls):
            calls.append((p, a, ls))
            return True

        r = m.run(fixed)["summary"]
        self.assertEqual(len(calls), 192)
        for a in m.ARMS:
            self.assertEqual(r[a]["hits"], 48)
            self.assertEqual(r[a]["false_accept"], 48)
            self.assertEqual(r[a]["robust"], 0)

    def test_control(self):
        self.assertEqual(
            m.run(lambda *_: None)["summary"], dict(passed=None, missing=192)
        )
        p = m.cases()[0]
        self.assertEqual(m.score(p, [True, False, False, True] * 2)["robust"], 1)
        self.assertEqual(m.score(p, [True, False] * 4)["robust"], 0)

    def test_rule(self):
        self.assertTrue(m.accept(8, 5, 40, 8))
        self.assertFalse(m.accept(8, 6, 46, 3))
        self.assertFalse(m.accept(12, 4, 39, 8))
        self.assertFalse(m.accept(9, 4, 41, 9))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "claim_check.json").read_text().strip())


class InvalidResponse(unittest.TestCase):
    def test_one_invalid_only_reports_missing(self):
        answers = iter([True] * 95 + [None] + [False] * 96)
        actual = m.run(lambda *_: next(answers))
        self.assertEqual(actual, dict(summary=dict(passed=None, missing=1)))
        self.assertIsNone(next(answers, None))


class SuppressedResults(unittest.TestCase):
    def test_other_panel_tasks_also_suppress_partial_choices(self):
        import code_rotation
        import inline_choice
        import conditional_vote

        for study, n in [
            (code_rotation, 168),
            (inline_choice, 96),
            (conditional_vote, 144),
        ]:
            with self.subTest(study=study):
                replies = iter([""] + ["00"] * (n - 1))
                summary = dict(passed=None, missing=1)
                if study == code_rotation:
                    summary["valid"] = n - 1
                self.assertEqual(
                    study.run(lambda *_: next(replies)), dict(summary=summary)
                )
                self.assertIsNone(next(replies, None))

    def test_render_does_not_add_usage_to_excluded_runs(self):
        import code_rotation
        import json

        for runner in (m.replay, code_rotation.replay):
            with self.subTest(runner=runner):
                result = {"summary": {"passed": None, "missing": 1}}
                self.assertEqual(
                    json.loads(runner("not_collected", lambda ask: result)), result
                )
