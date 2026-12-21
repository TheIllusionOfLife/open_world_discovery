import unittest
import lever_branch as d


class TestStudy(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(d.EDGE, "01011010")
        self.assertEqual(d.VOTE, "00010111")

    def test_uniform(self):
        for t in (d.EDGE, d.VOTE):
            a = d.bench([1] * 128, t)
            self.assertEqual(a["fixed"], 0.25)
            self.assertEqual(a["adaptive"], 0)
            self.assertEqual(a["greedy"], 0.25)

    def test_flip(self):
        w = d.world("check", 7)
        self.assertEqual(d.cost(w, d.EDGE, "GLR"), 0)
        self.assertGreater(d.cost(w, d.EDGE, "GRL"), 0.3)

    def test_repeat(self):
        self.assertEqual(d.world("x", 5), d.world("x", 5))
        self.assertNotEqual(d.world("x", 6), d.world("x", 5))
