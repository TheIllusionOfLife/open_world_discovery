import unittest
import muse_match as d


class TestStudy(unittest.TestCase):
    def test_pair(self):
        t = lambda i, b: dict(i=i, a="a", line=dict(hit=b))
        self.assertEqual(
            d.pair([t(1, True), t(0, False)], [t(0, True), t(1, True)], "line", "a"),
            [0, 1, 1, 0],
        )
        with self.assertRaises(ValueError):
            d.pair([t(0, True)], [t(1, True)], "line", "a")

    def test_corruption(self):
        with self.assertRaises(ValueError):
            d.pair([], [], "strict", "a")
