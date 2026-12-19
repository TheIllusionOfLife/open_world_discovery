import unittest
import frontier_induce as m


class Tests(unittest.TestCase):
    def test_disjoint(self):
        for b in range(6):
            for p in m.BUNDLES:
                self.assertFalse(set(p) & set(m.TEST))
                self.assertFalse(set(m.INIT) & set(m.TEST))
                self.assertEqual(len(set(p)), 3)

    def test_frozen(self):
        self.assertEqual(m.formula("x+2*y\nexplanation"), "x+2*y")
        self.assertIsNone(m.formula("os.system()"))
        self.assertIsNone(m.formula("x/(x-y)"))
        self.assertEqual(m.score(None, "x+y"), 0)
        self.assertEqual(m.score("y+x", "x+y"), 1)

    def test_controls(self):
        self.assertGreater(m.matches("2*x+y", m.BUNDLES[0]), 1)
        self.assertEqual(m.matches("2*x+y", m.BUNDLES[2]), 1)
