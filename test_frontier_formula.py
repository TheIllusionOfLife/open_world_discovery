import unittest
import frontier_formula as m


class Tests(unittest.TestCase):
    def test_language(self):
        self.assertEqual(m.term("max(x,y)/(x+y)", 2, 3), m.Fraction(3, 5))
        for src in ("x**y", "f(x,y)", "x/(y-y)", "x.__class__", "x" * 500):
            with self.assertRaises(ValueError):
                m.term(src, 2, 3)

    def test_optimum(self):
        for b in range(10):
            r = m.lab("cell", b)
            self.assertEqual(m.values(r)[m.select("max(x,y)", r)], max(m.values(r)))

    def test_failure(self):
        self.assertEqual(m.freeze("not a formula"), "0")
