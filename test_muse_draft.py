import unittest
import muse_draft as d


class TestStudy(unittest.TestCase):
    def test_codec(self):
        self.assertEqual(d.parse("note\n**XY**", 0), "BV")
        self.assertEqual(d.parse("XY", 1), "VR")
        for x in ["X", "XY?", "**XX", "XYZ", "XY is good"]:
            self.assertIsNone(d.parse(x, 1))

    def test_order(self):
        for t in d.POLICIES:
            for i in range(3):
                self.assertEqual(d.parse(d.encode(t, i), i), t)

    def test_diagnostics(self):
        costs = [dict(BB=1, VV=3), dict(BB=3, VV=2)]
        self.assertEqual(d.diagnose("BB", costs), [1, 0])
