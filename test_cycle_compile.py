import unittest
import cycle_compile as study


class TestStudy(unittest.TestCase):
    def test_no_salvage(self):
        self.assertIsNone(study.parse("LR."))
        self.assertIsNone(study.parse("L R"))
        self.assertEqual(study.parse(" RR "), "RR")

    def test_invalid_fallback(self):
        self.assertEqual(study.deploy("guess"), "LL")

    def test_all_policies(self):
        self.assertEqual(len(study.TABLES), 4)
