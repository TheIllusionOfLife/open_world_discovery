import unittest
import pulse_holdout as study


class TestStudy(unittest.TestCase):
    def test_gate(self):
        self.assertTrue(study.passes([[1] * 8, [1] * 8]))
        self.assertFalse(study.passes([[2] * 8, [0] * 4 + [4] * 4]))
        self.assertFalse(study.passes([[1] * 8, [0.99] * 8]))
        self.assertTrue(study.passes([[0.01] * 8, [1] * 8], transfer=True))

    def test_alignment(self):
        with self.assertRaises(ValueError):
            study.freeze([{"i": 0, "best": "c", "log": [1]}] * 8, 1)

    def test_baseline(self):
        self.assertEqual(study.score(0, "0"), (100, False))
        self.assertEqual(study.score(0, "1/0"), (100, True))
