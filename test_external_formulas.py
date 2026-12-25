import math
import unittest
from statistics import mean

import external_formulas as e
from shake_lab import split, errors


class ExternalTransferTest(unittest.TestCase):
    def test_screen_and_target_mapping(self):
        rows = e.external()
        self.assertEqual(len(rows), 102)
        self.assertEqual(len(e.external(20)), 97)
        self.assertTrue(all(len(r) == 9 and r[7] == 28 for r in rows))
        self.assertTrue(all(e.distance(r) > 10 for r in rows))
        sample = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
        self.assertEqual(e.parse(sample), (2, 3, 4, 5, 6, 7, 8, 28, 11))
        for bad in [sample[:-1], sample[:-1] + [float("nan")]]:
            with self.assertRaises(ValueError):
                e.parse(bad)

    def test_prediction_never_sees_query_labels_and_matches_source_fit(self):
        train, _, rows = split(0)
        p = e.predict(train, rows, "s*log(a)")
        self.assertEqual(
            p, e.predict(train, [r[:8] + (-1000,) for r in rows], "s*log(a)")
        )
        for yhat, r, err in zip(p, rows, errors(0, "s*log(a)", True), strict=True):
            self.assertAlmostEqual(yhat, r[-1] - err, places=7)

    def test_paired_gain_and_leave_one_out(self):
        result = e.compare({"personal": [[0, 4], [0, 0]], "other": [[1, 1], [1, 1]]})
        self.assertAlmostEqual(result["rmse"]["personal"], math.sqrt(2) / 2)
        other = result["comparisons"]["other"]
        self.assertEqual(other["mix_wins"], 1)
        self.assertEqual(other["omit_one"], [0, 1])
        self.assertAlmostEqual(other["gain"], mean([1 - math.sqrt(2), 1]))

    def test_gate(self):
        scores = dict(continue_=0.06, other=0.05, reference=0.001)
        scores["continue"] = scores.pop("continue_")
        self.assertTrue(e.passed(scores))
        for key, threshold in (("continue", 0.049), ("other", 0.049), ("reference", 0)):
            self.assertFalse(e.passed(scores | {key: threshold}))
