import unittest
import retest_shift as d


class TestStudy(unittest.TestCase):
    def test_calibrated(self):
        p = ["0000", "1111"]
        w = [0.7, 0.3]
        for q in [None, 0]:
            self.assertAlmostEqual(d.actual(p, w, w, q, 0.1, 0.1), d.risk(p, w, q, 0.1))

    def test_flipped(self):
        self.assertAlmostEqual(
            d.actual(["0000", "1111"], [0.8, 0.2], [0.2, 0.8], None, 0.1, 0.1), 0.8
        )

    def test_sort(self):
        self.assertAlmostEqual(
            d.compare([(1, 0.25, -0.1, True), (2, 0.75, 0.3, False)])["rank"], 0.1
        )
