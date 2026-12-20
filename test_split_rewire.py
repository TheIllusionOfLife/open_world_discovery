import unittest
import split_rewire as d


class TestStudy(unittest.TestCase):
    def test_structure(self):
        for h, o, b, c in d.panels():
            self.assertEqual(len(d.compat(o)), 4)
            self.assertIn(h, d.compat(o))
            self.assertTrue(all(c not in v for v in d.compat(o)))
            self.assertEqual(
                len({j for x in o if not o[x] for j, y in enumerate(x) if y == "1"}), 4
            )

    def test_auto(self):
        for h, o, b, c in d.panels():
            for v in d.compat(o):
                self.assertEqual(d.auto(h, o, v + " 11111"), v != h)
            self.assertFalse(d.auto(h, o, ""))
