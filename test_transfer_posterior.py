import unittest
import transfer_posterior as t


class Study(unittest.TestCase):
    def test_solo(self):
        for n in range(5):
            self.assertAlmostEqual(t.accuracy(t.solve(0.25, n), 0.25), t.optimal(n))

    def test_confidence(self):
        self.assertEqual(t.solve(0.99, 1), (1, 0, 0, 0))
        self.assertGreaterEqual(
            t.accuracy(t.solve(0.4, 4), 0.4), t.accuracy(t.solve(0.4, 4, True), 0.4)
        )
