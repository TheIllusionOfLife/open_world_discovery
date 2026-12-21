import unittest
import encore_interact as d


class TestStudy(unittest.TestCase):
    def test_before(self):
        for labels in d.PANELS:
            p = d.plan(labels, False)
            self.assertNotIn("observed", p.lower())
            self.assertNotIn("result =", p)
            for b in range(2):
                r = d.follow(p, labels[0], b)
                self.assertIn(f"result = {b}", r)
                self.assertIn(f"first: {labels[0]}", r)

    def test_credit(self):
        self.assertEqual(d.credit("KTV", ["K", "T", "V"]), [True] * 3)
        self.assertEqual(d.credit("KTV", ["K", "V", "V"]), [True, False, True])
        self.assertEqual(d.credit("KTV", ["V", "T", "V"]), [False] * 3)

    def test_parser(self):
        self.assertIsNone(d.choice("K.", "KTV"))
        self.assertIsNone(d.choice("KT", "KTV"))
        self.assertEqual(d.choice(" V ", "KTV"), "V")
