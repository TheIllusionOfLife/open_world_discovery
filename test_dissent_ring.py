import unittest
import dissent_ring as d


class TestStudy(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(d.fault(0, 3), {11, 0, 1})
        self.assertEqual(len(d.worlds(11, 0.25)), 6)
        self.assertAlmostEqual(sum(v for v, _ in d.worlds(11, 0.75)), 1)

    def test_bayes(self):
        w = d.worlds(0, 0.5)
        self.assertLess(d.risk(w, [0]), d.risk(w, []))
        self.assertEqual(d.risk(w, list(range(12))), 0)
        self.assertAlmostEqual(d.risk(w, [0]), d.risk(d.worlds(9, 0.5), [9]))

    def test_retry(self):
        self.assertTrue(d.instruction("query", True).startswith("Answer"))
        self.assertEqual(d.instruction("query", False), "query")
