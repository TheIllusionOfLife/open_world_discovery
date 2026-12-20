import unittest
import retest_protect as d


class TestStudy(unittest.TestCase):
    def test_preserve(self):
        self.assertEqual(d.protect("1011", 1, "0100"), "1111")
        self.assertIsNone(d.protect("0010", 1, None))

    def test_errors(self):
        self.assertEqual(d.kind("0000", 0, "0111"), "copy")
        self.assertEqual(d.kind("0000", 0, "1000"), "infer")
        self.assertEqual(d.kind("0000", 0, "1001"), "both")

    def test_mix(self):
        self.assertEqual(d.mix(16, 0.5), 0.5)
        self.assertEqual(d.mix(14, 1), 0.125)
