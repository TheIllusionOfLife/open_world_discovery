import unittest
import dissent_scout as d


class TestStudy(unittest.TestCase):
    def test_transfer(self):
        self.assertEqual(d.results((1, 6), 0), d.results((1, 6), 11))
        self.assertEqual(len(d.ALL_PAIRS), 105)

    def test_design(self):
        self.assertEqual(d.parse("0100 1110"), (4, 14))
        self.assertEqual(d.parse("0000 101"), (0, 0))

    def test_expectation(self):
        self.assertAlmostEqual(d.selected_mean([(0, 1), (1, 0)]), 0.875)
        self.assertAlmostEqual(d.selected_mean([(0, 1), (0, 0)]), 0.5)
