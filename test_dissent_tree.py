import unittest
import dissent_tree as d


class TestStudy(unittest.TestCase):
    def test_mass(self):
        w = d.source(4, 0.75)
        u, v = d.children(w, 0, 0.2)
        self.assertAlmostEqual(sum(a for a, x in u + v), 1)
        self.assertAlmostEqual(sum(a for a, x in v), 0.65)

    def test_information(self):
        w = d.source(3, 0.75)
        self.assertAlmostEqual(d.finish(w), d.probe(w, 0, 0.5, 0))
        self.assertEqual(d.best(w, 0.3, 10)[1], -1)

    def test_bound(self):
        r = d.solve(3, 0.75, 0.2, 0.05)
        self.assertLessEqual(r["loss"]["adaptive"], r["loss"]["fixed"] + 1e-8)
