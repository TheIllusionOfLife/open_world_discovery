import unittest
import retest_queue as d


class TestStudy(unittest.TestCase):
    def test_fraction(self):
        self.assertEqual(
            d.allocate([(0.2, 0.1, True), (0.8, 0.8, False)], 0.3), (0.3, 0.15, 0)
        )

    def test_full(self):
        self.assertEqual(
            d.allocate([(0.25, 0.25, True), (0.75, 0, False)], 1), (0.25, 1, 0.25)
        )

    def test_paths(self):
        r = d.board(0)
        self.assertAlmostEqual(sum(x[0] for x in r), 1)
        self.assertTrue(all(0 <= g <= w for w, g, _ in r))
