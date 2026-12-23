import unittest
import transfer_requests as t


class Study(unittest.TestCase):
    def test_choice(self):
        self.assertGreater(t.info([1 / 8] * 8, 0), t.info([1 / 8] * 8, 1) - 1e-9)
        self.assertAlmostEqual(sum(t.update([1 / 8] * 8, 1, 1)), 1)
