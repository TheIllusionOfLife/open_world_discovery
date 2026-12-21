import unittest
import lever_tariff as d


class TestStudy(unittest.TestCase):
    def test_inputs(self):
        self.assertEqual(
            [d.width(p) for p in ["00000000", d.TAPS[0], d.EDGE, d.VOTE]], [0, 1, 2, 3]
        )

    def test_noise(self):
        self.assertAlmostEqual(d.loss([1] * 8, d.EDGE, d.EDGE, 0.1), 0.18)
        self.assertEqual(d.loss([1] * 8, d.VOTE, d.VOTE, 0.5), 0.5)

    def test_order(self):
        x = d.evaluate([1] * 128, d.VOTE, 0)
        self.assertEqual(x["one"], 0.25)
        self.assertEqual(x["extra"], 0.125)
