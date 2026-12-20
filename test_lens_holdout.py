import unittest
import lens_holdout as study


class TestStudy(unittest.TestCase):
    def test_gate(self):
        self.assertTrue(study.passes([[3, 3, 3, 0] * 3, [2] * 12]))
        self.assertFalse(study.passes([[4, 4, 0, 0] * 3, [2] * 12]))
        self.assertFalse(study.passes([[2] * 12, [1.99999] * 12]))
        self.assertFalse(study.passes([[2] * 12]))

    def test_no_reordering(self):
        with self.assertRaises(ValueError):
            study.freeze([{"i": 2, "log": [0], "best": "0"}], range(1), 1)

    def test_linear(self):
        self.assertEqual(study.held(0, "1/0"), (100, True))
