import unittest
import transfer_atomic as t


class Study(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(t.parse("red, blue", 2), ["red", "blue"])
        self.assertEqual(t.parse("red red blue", 2), ["?", "?"])

    def test_order(self):
        self.assertEqual(t.undo([2, 3, 4, 1], 1), [1, 2, 3, 4])
