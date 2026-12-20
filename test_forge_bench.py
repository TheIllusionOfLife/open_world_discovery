import unittest
import forge_bench as d


class TestStudy(unittest.TestCase):
    def test_truth(self):
        self.assertEqual(d.utility(0, [0.5, 0.4, 0.2, 0.7]), 0.2)
        self.assertAlmostEqual(d.utility(4, [0.5, 0.4, 0.2, 0.7]), 0.3)

    def test_loss(self):
        x = d.sample(0, False)
        self.assertEqual(len(x), 128)
        self.assertEqual(d.regret("D*C", 0, x), 0)
        self.assertGreater(d.regret("", 0, x), 0)
        self.assertNotEqual(x, d.sample(0, True))
