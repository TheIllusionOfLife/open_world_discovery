import unittest
import transfer_binding as t


class Study(unittest.TestCase):
    def test_stable(self):
        self.assertEqual(t.stable(["A", "B"]), 0)
        self.assertIsNone(t.stable(["A", "A"]))
        self.assertIsNone(t.stable(["", "B"]))
