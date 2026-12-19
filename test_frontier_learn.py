import unittest
import frontier_learn as m


class Tests(unittest.TestCase):
    def test_fallback(self):
        self.assertEqual(m.parse(" ABC "), "ABC")
        for x in ["AA", "ABC\nABC", "AAZ", "abc", ""]:
            self.assertEqual(m.parse(x), "AAA")

    def test_mask(self):
        self.assertEqual(m.display([(1, "ACB", "C")], True), "low ACB ?")
        self.assertEqual(m.display([(2, "ABC", "C")]), "high ABC C")

    def test_paired(self):
        rows = [m.score(7, "ABC", {"a": "ABC", "b": "AAA"})]
        self.assertEqual(m.report(rows, "b")["a"]["perfect"], 1)
        self.assertGreater(m.report(rows, "b")["a"]["delta"][0], 0)
