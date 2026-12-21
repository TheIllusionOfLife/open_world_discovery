import unittest
import retest_rival as d


class TestStudy(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(d.judge("0010 1010 00", "0010", 0)["success"])

    def test_reject(self):
        for v in ("0010 0010 00", "0010 1010 01", "0010 1011 00", "0010 1010 00!"):
            self.assertFalse(d.judge(v, "0010", 0)["success"])

    def test_mechanical(self):
        for r, h in d.CASES:
            self.assertTrue(d.judge(d.baseline(r, h), r, h)["success"])
