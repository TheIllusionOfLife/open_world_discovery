import unittest
import transfer_instrument as t


class Study(unittest.TestCase):
    def test_truth(self):
        self.assertEqual(sum(t.HI), 6)
        self.assertNotIn("18", t.train("sand", True, 1))
        self.assertEqual(t.train("sand", False, 2), t.train("sand", True, 0))
