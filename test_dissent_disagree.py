import unittest
import dissent_disagree as d


class TestStudy(unittest.TestCase):
    def test_separate(self):
        t = d.case("auto", 1, 300)
        a, b = d.pool(t)
        self.assertFalse(set(a) & set(b))
        self.assertGreaterEqual(len(a), 8)

    def test_decision(self):
        self.assertEqual(d.select([[3, 2], [2, 3]]), 1)
        self.assertEqual(d.select([[1, 3], [2, 3]]), 0)

    def test_rank(self):
        self.assertEqual(d.order([1, 2, 3], [0, 0, 4, 2], "high"), [2, 3, 1])
