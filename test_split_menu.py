import unittest
import split_menu as d


class TestStudy(unittest.TestCase):
    def test_menu(self):
        for h, o in d.worlds():
            a, b = d.orders(h)
            self.assertEqual(a, b[::-1])
            self.assertEqual(set(a), set(d.PAIRS) - {h})
            self.assertEqual(len(set(a) & set(d.compat(o))), 3)

    def test_decode(self):
        a, b = d.orders("AB")
        self.assertIsNone(d.select(a, None))
        self.assertEqual(d.select(a, "A"), d.select(b, "I"))
