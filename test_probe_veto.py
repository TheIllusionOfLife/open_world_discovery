import unittest
import probe_veto as study


class TestStudy(unittest.TestCase):
    def test_commitment(self):
        self.assertEqual(study.pair("B1", "ABC"), ("B", 1))
        for x in ("B", "B2", "A0B1", ""):
            self.assertIsNone(study.pair(x, "ABC"))

    def test_truth(self):
        self.assertEqual(
            study.outcome((1, 0, 0, 0, 1, 1), (0, 0, 0, 1, 1, 1), 1), ("K", 1, 3)
        )
        self.assertEqual(
            study.outcome((1, 0, 0, 0, 1, 1), (0, 0, 0, 1, 1, 1), 0), ("R", 0, 3)
        )
