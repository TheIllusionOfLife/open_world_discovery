import unittest
import encore_routing as d


class TestRouting(unittest.TestCase):
    def test_old(self):
        a = d.batch(d.archived("execute"), "gemma", 192)
        self.assertEqual(a["total"], 20)
        self.assertEqual(a["stable"], 0)

    def test_stop(self):
        good = {"reason": "stop", "raw": "AB", "limit": 90, "seconds": 2}
        self.assertEqual(d.status(good, True), "ok")
        self.assertEqual(d.status(good | {"reason": "length"}, True), "length")
        self.assertEqual(d.status(good | {"seconds": 91}, True), "timeout")
        self.assertEqual(d.status(good, False), "format")

    def test_stable(self):
        self.assertEqual(d.stability([[True, False], [True, True]]), 1)
        with self.assertRaises(ValueError):
            d.stability([[True], [True, False]])

    def test_difference(self):
        self.assertEqual(
            d.paired([1, 0, 1, 0], [1, 1, 0, 0]),
            dict(both=1, muse=1, gemma=1, neither=1),
        )
