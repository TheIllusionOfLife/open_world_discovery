import unittest
import cycle_audit as study


class TestStudy(unittest.TestCase):
    def test_expected(self):
        self.assertEqual(study.score("LR", "LR"), (1, 0.75))
        self.assertEqual(study.score("LL", "LR"), (0.75, 0.75))

    def test_bad_model(self):
        with self.assertRaises(ValueError):
            study.check("model", "a", "b")

    def test_integrity(self):
        totals = study.run()
        self.assertLessEqual(totals["calls"], 1200)
        self.assertEqual(totals["calibration"], 18)
        self.assertEqual(totals["paths"]["address"]["correct"], 29)
