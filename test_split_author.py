import unittest
import split_author as d


class TestStudy(unittest.TestCase):
    def test_cube(self):
        r = d.make(d.data("auto", 3), "check")
        self.assertEqual(len(r["x"]), 12)
        self.assertTrue(all(0 <= v <= 1 for x in r["x"] for v in x))
        self.assertEqual(d.error("C", r), d.result(r, 1))
        self.assertEqual(d.error("?", r), d.result(r, "random"))

    def test_behavior(self):
        r = {"x": [[1, 0, 0, 0], [0, 1, 1, 0]], "loss": [10, 30]}
        self.assertEqual(d.error("C-S", r), 20)
        self.assertEqual(d.distinct(["D", "2*D", "S"], [r]), 2)
