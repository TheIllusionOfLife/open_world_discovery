import unittest
import cycle_precision as study


class TestStudy(unittest.TestCase):
    def test_constant(self):
        self.assertEqual(study.interval([0.125] * 12, 0.05), [0.125, 0.125])

    def test_not_enough(self):
        with self.assertRaises(ValueError):
            study.interval([0.25] * 4, 0.05)

    def test_one_stratum(self):
        x = [0] * 12
        x[0] = 0.25
        self.assertEqual(study.interval(x, 0.05), [0, 0.0625])

    def test_zero_variance(self):
        self.assertIsNone(study.need([0] * 12))
