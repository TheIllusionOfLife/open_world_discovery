import unittest
import split_field as d


class TestStudy(unittest.TestCase):
    def test_basis(self):
        self.assertEqual(len(d.basis(3)), 20)
        self.assertEqual(len(set(d.basis(3))), 20)

    def test_vote(self):
        self.assertEqual(d.vote([0, 3], 2), 0)
        self.assertEqual(d.vote([1, 3, 2], 2), 3)

    def test_leakage(self):
        base = [(0, 0), (1, 1)]
        a = d.describe(base, [0, 1], [0, 1], 1)
        self.assertEqual(a["before"], 2)
        self.assertEqual(a["pred"][0][0], 2)
        self.assertEqual(len(a["x"]), 2)

    def test_draw(self):
        r = d.draw("wine", 1, 0)
        self.assertEqual(len(set(r["ids"])), 20)
        self.assertEqual(len(r["loss"]), 12)
        self.assertLessEqual(min(r["loss"]), d.result(r, 0))
