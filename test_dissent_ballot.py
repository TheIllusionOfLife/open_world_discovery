import unittest
import dissent_ballot as d


class TestStudy(unittest.TestCase):
    def test_votes(self):
        self.assertEqual(d.minority([1, 2, 3, 4], [0, 1, 2, 3]), 1 / 6)
        self.assertEqual(d.minority([1, 1, 1], [0, 1, 2]), 0)

    def test_deploy(self):
        self.assertEqual(len(d.options(d.draw("auto", 1, 6010))), 3)
        self.assertEqual(set(d.codebook(0)), set("ABC"))
        self.assertEqual(d.decode("?", d.codebook(0)), "uniform")

    def test_phases(self):
        self.assertTrue(d.training(0))
        self.assertFalse(d.training(12))
