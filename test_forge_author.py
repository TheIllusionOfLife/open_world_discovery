import unittest
import forge_author as d


class TestStudy(unittest.TestCase):
    def test_math(self):
        self.assertEqual(d.score("2*C+S*(T-D)", [0.25, 0.5, 0.5, 0.75]), 1.25)
        self.assertIsNone(d.score("C**5", [1] * 4))
        self.assertIsNone(d.score("open('x')", [1] * 4))
        self.assertIsNone(d.score("C/0", [1] * 4))

    def test_ties(self):
        row = dict(x=[[0, 1, 0, 1], [0, 1, 1, 1], [0, 0, 1, 1]], e=[99, 97, 107])
        self.assertEqual(d.loss("C", row), 98)
        self.assertEqual(d.loss("?", row), 101)

    def test_scaled(self):
        t = d.scale([[1, 0, 2, 3], [2, 0, 4, 3], [0, 0, 1, 6]])
        self.assertEqual(t[0], [0.5, 0, 0.5, 0.5])

    def test_split(self):
        rows = d.build(1)
        self.assertEqual(len(rows), 96)
        self.assertEqual({r["p"] for r in rows}, {1})
