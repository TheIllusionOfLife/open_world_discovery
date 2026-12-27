import json
import unittest
import local_check as lc
import plant_cases as pc


class PaidCheck(unittest.TestCase):
    def test_development(self):
        blocks = lc.panels(2011)
        self.assertEqual(len(blocks), 24)
        v = [lc.score(b) for b in blocks]
        out = lc.summary(v)
        self.assertEqual((out["yes"], out["no"]), (10, 3))
        for actual, want in zip(
            out["loss"], [84.257, 83.968, 79.747, 83.632], strict=True
        ):
            self.assertAlmostEqual(actual, want, 3)

    def test_first_probe_is_not_free(self):
        for b in lc.panels(2011):
            a, p, m, k, decision = lc.plan(b)
            self.assertIn(k, p)
            self.assertIn(k, m)
            self.assertEqual(len(set(m)), 3)
            self.assertEqual(set(m) - set(a), {k} if a != p else set())
            h = [
                r if j < 12 or j == k else (*r[:-1], 99999 + j) for j, r in enumerate(b)
            ]
            self.assertEqual(lc.plan(b), lc.plan(h))
            self.assertEqual(decision is None, a == p)
            self.assertAlmostEqual(
                lc.score(b)["loss"][0], pc.losses(b)[pc.BATCHES.index(a)]
            )

    def test_matched_and_equal_actions(self):
        self.assertEqual(
            lc.gains([(1, 2, 5, 2, True), (4, 6, 3, 3, False)]), [0, 1.5, 1.5, 1.5]
        )
        self.assertEqual(lc.gains([(4, 4, 4, 4, None)]), [0] * 4)
        self.assertFalse(
            lc.passed([[0.5] * 4, [0.5] * 4], [0.5] * 4, [(10, 10), (9, 12)])
        )

    def test_offline(self):
        self.assertEqual(
            json.loads(json.dumps(lc.run())),
            json.loads((pc.ROOT / "local_check.json").read_text()),
        )
