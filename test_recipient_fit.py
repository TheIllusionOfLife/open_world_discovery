import unittest
from collections import Counter

from external_formulas import external
import recipient_fit as rf


class RecipeTest(unittest.TestCase):
    def test_each_mix_held_once(self):
        rows = external()
        for exclusion in [None, 20]:
            seen = []
            for train, test in rf.folds(rows, exclusion):
                self.assertEqual(len(test), 17)
                if exclusion is None:
                    self.assertEqual(len(train), 85)
                self.assertFalse(set(train) & set(test))
                if exclusion:
                    for a in train:
                        for b in test:
                            self.assertGreater(
                                max(abs(x - y) for x, y in zip(a[:7], b[:7])), exclusion
                            )
                seen.extend(test)
            self.assertEqual(Counter(rows), Counter(seen))
        with self.assertRaises(ValueError):
            list(rf.folds(rows[:12]))

    def test_affine_restores_scale_and_offset(self):
        self.assertEqual(rf.affine([2, 3, 5], [7, 9, 13], [4, 1]), [11, 5])
        self.assertEqual(rf.affine([1, 1], [6, 8], [1]), [7])

    def test_fit_ignores_held_strengths(self):
        train, test = next(rf.folds(external()))
        result = rf.transfer(train, test, "c/w", 0)
        self.assertEqual(set(result), {"frozen", "affine", "local"})
        self.assertEqual(
            result, rf.transfer(train, [r[:8] + (-1234,) for r in test], "c/w", 0)
        )
        known = [r[:8] + (7 + 100 * r[0] / r[3],) for r in train]
        for pred, row in zip(
            rf.transfer(known, test, "c/w", 0)["local"], test, strict=True
        ):
            self.assertAlmostEqual(pred, 7 + 100 * row[0] / row[3], places=6)

    def test_guard_against_single_history(self):
        gains = {
            "continue": 0.05,
            "other": 0.05,
            "linear": 0.001,
            "reference": 0.001,
            "affine_personal": 0.05,
        }
        drop = {"continue": 0.001, "other": 0.001}
        self.assertTrue(rf.passed(gains, drop))
        self.assertFalse(rf.passed(gains, drop | {"other": 0}))
        for name in gains:
            self.assertFalse(rf.passed(gains | {name: 0}, drop))

    def test_pool_before_root(self):
        self.assertEqual(rf.score([0, 0], [0, 4]), 8**0.5)
