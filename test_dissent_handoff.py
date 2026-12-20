import unittest
import dissent_handoff as d


class TestStudy(unittest.TestCase):
    def test_space(self):
        self.assertEqual(len(d.space(7)), 27)
        self.assertTrue(all(7 in v for v in d.space(7)))
        self.assertEqual(len(d.PAIRS), 465)

    def test_read(self):
        self.assertEqual(d.parse5("10101 11111"), (21, 31))
        self.assertEqual(d.parse5("0000 00009"), (0, 0))

    def test_rate(self):
        s = d.eval_plan(7, (1, 2))
        self.assertAlmostEqual(s[0], (s[1] + s[2]) / 32, places=5)
        self.assertEqual(s, d.eval_plan(4, (1, 2)))
