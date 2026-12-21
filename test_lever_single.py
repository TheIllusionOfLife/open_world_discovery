import unittest
import lever_single as d


class TestStudy(unittest.TestCase):
    def test_unit(self):
        p, k = d.unit(0, 4)
        self.assertEqual(k, "BA")
        self.assertNotIn("Unit 3.", p)
        self.assertIn("Unit 4.", p)

    def test_invalid(self):
        self.assertEqual(d.kind("AB.", "AB"), "invalid")
        self.assertEqual(d.kind("AC", "AB"), "first")
        self.assertEqual(d.kind("CB", "AB"), "second")

    def test_pairs(self):
        self.assertEqual(d.pairs([True] * 8), 3)
        self.assertEqual(d.pairs([True] * 3 + [False] * 5), 0)
