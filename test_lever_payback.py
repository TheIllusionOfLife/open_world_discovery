import unittest
import lever_payback as d


class TestStudy(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(d.payback(0.25, 0.125, 1), 8)
        self.assertIsNone(d.payback(0.1, 0.2, 1))

    def test_switch(self):
        self.assertEqual(d.best({"saved": 0.3, "one": 0.1}, 1), "saved")
        self.assertEqual(d.best({"saved": 0.3, "one": 0.1}, 12), "one")

    def test_mix(self):
        self.assertEqual(
            d.mix(
                dict(same={"one": 0.3}, switch={"one": 0.2}, other={"one": 0.1}),
                (1, 0, 0),
            ),
            {"one": 0.3},
        )
