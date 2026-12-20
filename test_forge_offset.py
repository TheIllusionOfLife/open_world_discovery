import unittest
import forge_offset as d


class TestStudy(unittest.TestCase):
    def test_expression(self):
        self.assertEqual(d.rule(" - S * T "), "4*C-S*T")
        self.assertEqual(d.rule("D"), "C")
        self.assertEqual(d.rule("-S*T-D"), "C")
        self.assertEqual(len(d.EDITS), 12)

    def test_effect(self):
        t = dict(x=[[1, 1, 0, 0], [0, 0, 1, 1], [1, 0, 0, 0]], e=[5, 1, 7])
        self.assertEqual(d.gap([t]), [-1, 1, 1])
