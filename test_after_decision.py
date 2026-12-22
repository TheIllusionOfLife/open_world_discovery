import unittest
import after_decision as study


class TestStudy(unittest.TestCase):
    def test_unit(self):
        r = study.summary([[0.0, 1.0], [1.0, 1.0], [0.0, 0.0]])
        self.assertAlmostEqual(r["mean"], 0.5)
        self.assertEqual(r["drop"], [0.25, 0.75])

    def test_reject_duplicate(self):
        rows = study.load("second")["records"]
        with self.assertRaises(ValueError):
            study.run(rows + [rows[0]])
