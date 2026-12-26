from itertools import permutations
import json
from pathlib import Path
import unittest

import air_lessons as al


# The first row rewards probe zero, the next rewards probe one.
LEFT = (0, 1, 0, 0, 0, 1, 0)
RIGHT = (1, 0, 1, 0, 0, 1, 0)


class AirLessons(unittest.TestCase):
    def test_strict_directions_no_noon_and_missing(self):
        begin = [1.0] * 7
        self.assertEqual(al.signs(begin, [2, 2, 0, 1, 1, 2, 0]), "1110010")
        self.assertEqual(al.signs(begin, begin), "0000000")
        self.assertEqual(al.signs(begin, None), "-")
        self.assertEqual(al.STARTS, (0, 6, 13, 18))

    def test_empty_and_tied_context_has_canonical_choice(self):
        self.assertEqual(al.fit([LEFT, RIGHT], 5), (0, 1, 0))
        self.assertEqual(al.fit([RIGHT], 5), (0, 1, 1))
        self.assertEqual(al.fit([LEFT, RIGHT], 6), (1, 0, 2))

    def test_counterexamples_and_exchange_do_not_use_exam(self):
        warm1 = [LEFT] * 8
        # Same state in all lessons. The second learner has the same
        # empty-state default as the first unless we change its context.
        right0 = (0, *RIGHT[1:])
        warm2 = [right0] * 8
        pool = [LEFT] * 12 + [right0] * 20
        arms = al.teach(warm1 + warm2 + pool, 5)
        self.assertEqual(arms[0]["indices"]["C"], list(range(12, 20)))
        self.assertEqual(arms[1]["indices"]["C"], list(range(8)))
        self.assertEqual(arms[0]["indices"]["B"], arms[1]["indices"]["C"])
        self.assertEqual(arms[1]["indices"]["B"], arms[0]["indices"]["C"])
        self.assertEqual(arms[0]["policies"]["C"], (0, 0, 0))
        with self.assertRaises(ValueError):
            al.teach(warm1 + warm2 + pool + [LEFT], 5)
        same = al.teach(warm1 * 2 + pool, 5)
        self.assertEqual(same[0]["indices"]["B"], same[0]["indices"]["C"])

    def test_exact_permutation_keeps_actions_and_real_measurements(self):
        exam = [LEFT, RIGHT, RIGHT]
        scores = al.evaluate((0, 1, 1), exam, 5)
        self.assertEqual(scores["true"], 1)
        self.assertEqual(scores["pooled"], 2 / 3)
        reference = (
            sum(
                sum(r[a + 1] == r[5] for a, r in zip(order, exam))
                for order in permutations((0, 1, 1))
            )
            / 18
        )
        self.assertAlmostEqual(scores["permuted"], reference)
        self.assertEqual(al.evaluate((0, 0, 0), exam, 5)["permuted"], 1 / 3)

    def test_month_is_unit(self):
        self.assertEqual(al.average([{"a": 0.0}, {"a": 1.0}]), {"a": 0.5})
        self.assertEqual(al.average([{"a": 0.0}, {"a": 0.0}, {"a": 1.0}]), {"a": 1 / 3})

    def test_registered_evidence(self):
        expected = json.loads(Path("evidence/air_lessons.json").read_text())
        self.assertEqual(len(expected["months"]), 36)
        self.assertEqual(expected, json.loads(json.dumps(al.run())))
