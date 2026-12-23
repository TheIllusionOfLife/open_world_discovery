import unittest
import transfer_decoder as t


class Study(unittest.TestCase):
    def test_delegate(self):
        self.assertEqual(t.hit("0010", 0), 1)
        self.assertEqual(t.hit("1101", 1), 0)
        self.assertEqual(t.hit("0110", 0), 0.5)
        self.assertEqual(t.hit("", 1), 0)
