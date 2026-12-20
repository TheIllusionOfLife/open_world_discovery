import unittest
import muse_budget as d


class TestStudy(unittest.TestCase):
    def test_flag(self):
        from muse_session import request

        self.assertIs(request("gemma", "x", 512, think=False)["think"], False)
        self.assertIs(request("gemma", "x", 512)["think"], True)
        self.assertEqual(request("muse", "x", 512)["think"], "low")

    def test_paired(self):
        self.assertEqual(
            d.changes([True, False, True], [False, True, True]), [1, 1, 1, 0]
        )
        with self.assertRaises(ValueError):
            d.changes([True], [])
