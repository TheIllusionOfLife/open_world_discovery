import unittest
import lever_reuse as d


class TestStudy(unittest.TestCase):
    def test_transfer(self):
        t = d.RULES["E5+"]
        self.assertAlmostEqual(d.value([1] * 8, t, t), 0.115)

    def test_fixed(self):
        p = d.choices(0, "E")
        self.assertEqual(p["mechanical"], [d.RULES["E3+"]])
        self.assertEqual(len(p["mix"]), 2)

    def test_root(self):
        self.assertAlmostEqual(d.threshold(-0.4, 0.1), 0.8)
        self.assertIsNone(d.threshold(-0.4, -0.1))

    def test_seed(self):
        self.assertNotEqual(d.case(0, 0), d.case(0, 1))
