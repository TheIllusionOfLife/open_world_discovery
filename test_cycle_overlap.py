import unittest
import cycle_overlap as study


class TestStudy(unittest.TestCase):
    def test_unseen(self):
        self.assertEqual(study.optimal(0, 0)["adaptive"], 0.75)

    def test_one(self):
        self.assertEqual(study.optimal(1, 0)["adaptive"], 0.8125)

    def test_normalized(self):
        for n in range(6):
            self.assertAlmostEqual(sum(a for a, b in study.distribution(n)), 1)

    def test_monotone(self):
        values = [r["adaptive"] for r in study.run()]
        self.assertEqual(values, sorted(values))
