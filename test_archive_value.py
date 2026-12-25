import unittest
from collections import Counter
from math import sqrt
from statistics import mean

import archive_value as av
from external_formulas import external
from recipient_fit import folds
from shake_lab import feature


class ArchiveTest(unittest.TestCase):
    def test_same_budget_and_equivalent_omissions(self):
        archive, ratios = av.libraries()
        for items in (archive, ratios):
            self.assertEqual(items[0], "0")
            self.assertEqual(len(set(items)), 13)
            self.assertEqual(len(items), 13)
        items = av.originals()
        self.assertEqual(len(items), 15)
        self.assertIn(items[2], archive)
        self.assertNotIn(items[6], archive)
        ratios7 = [feature(items[6], x) / feature(items[2], x) for x in external()]
        self.assertGreater(max(ratios7) - min(ratios7), 0.02)
        for i, j in [(9, 1), (12, 6)]:
            self.assertNotIn(items[i - 1], archive)
            factors = [
                feature(items[i - 1], x) / feature(items[j - 1], x) for x in external()
            ]
            self.assertAlmostEqual(max(factors), min(factors))

    def test_restore_seventh_without_changing_primary(self):
        primary, _ = av.libraries()
        swapped, full = av.sensitivity_libraries()
        items = av.originals()
        self.assertEqual(set(full), set(primary) | {items[6]})
        self.assertEqual(len(full), 14)
        self.assertEqual(swapped, [x for x in full if x != items[2]])

    def test_inner_partitions_are_complete_and_separate(self):
        train, held = next(folds(external()))
        seen = []
        for fit, validation in av.inner(train):
            self.assertEqual(len(fit), 68)
            self.assertFalse(set(fit) & set(validation))
            self.assertFalse(set(fit + validation) & set(held))
            seen.extend(validation)
        self.assertEqual(Counter(seen), Counter(train))
        with self.assertRaises(ValueError):
            list(av.inner(train[:12]))

    def test_selection_cannot_follow_held_truth(self):
        train, held = next(folds(external()))
        candidates = ["0", "c/w", "w/c"]
        result = av.block(train, held, candidates)
        altered = av.block(train, [r[:8] + (1000,) for r in held], candidates)
        self.assertEqual(result["chosen"], altered["chosen"])
        self.assertEqual(result["inner_sse"], altered["inner_sse"])
        self.assertNotEqual(result["sse"], altered["sse"])
        self.assertLessEqual(result["oracle_sse"], result["sse"])
        self.assertEqual(
            result["chosen"], min(result["inner_sse"], key=result["inner_sse"].get)
        )
        constant = [r[:8] + (0,) for r in train]
        self.assertEqual(av.select(constant, candidates)[0], "0")

    def test_inner_score_selects_actual_nonlinearity(self):
        train, _ = next(folds(external()))
        rows = [r[:8] + (r[0] / r[3],) for r in train]
        self.assertEqual(av.select(rows, ["0", "w/c", "c/w"])[0], "c/w")

    def test_pooled_loss_and_gate(self):
        self.assertAlmostEqual(av.pooled([1, 9], 5), sqrt(2))
        self.assertNotEqual(av.pooled([1, 9], 5), mean([1, 1.5]))
        self.assertTrue(av.passed(0.05, 4, 0.01, 0.01, 0.01))
        for args in [
            (0.049, 6, 1, 1, 1),
            (1, 3, 1, 1, 1),
            (1, 6, 0, 1, 1),
            (1, 6, 1, 0, 1),
            (1, 6, 1, 1, 0),
        ]:
            self.assertFalse(av.passed(*args))
