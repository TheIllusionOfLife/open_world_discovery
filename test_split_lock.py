import unittest
import split_lock as d


class TestStudy(unittest.TestCase):
    def test_report(self):
        self.assertEqual(d.signed([1, 0.5], True), "worse 0.500")
        self.assertEqual(d.signed([0.5, 1], False), "worse 0.500")
        self.assertEqual(d.signed([0, 0], True), "unchanged")

    def test_gap(self):
        self.assertTrue(d.passes({"plain": 2, "initial": 2.3, "blank": 3, "invert": 4}))
        self.assertFalse(
            d.passes({"plain": 2, "initial": 2.2, "blank": 3, "invert": 4})
        )

    def test_weight(self):
        r = {"loss": [4, 2], "x": [[1, 0, 0, 0], [0, 1, 0, 0]]}
        self.assertEqual(d.policy(["D", "C", "C"], r), 2.666667)
