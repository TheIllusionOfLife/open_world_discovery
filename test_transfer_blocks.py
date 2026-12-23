import unittest
import transfer_blocks as t


class Study(unittest.TestCase):
    def test_balance(self):
        v = t.assign(t.Random(4), 2)
        self.assertEqual([sum(v[i : i + 4]) for i in range(0, 48, 4)], [2] * 12)
        self.assertEqual(sum(t.assign(t.Random(4), 1)), 24)
