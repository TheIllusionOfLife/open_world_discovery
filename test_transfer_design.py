import unittest
import transfer_design as t


class Study(unittest.TestCase):
    def test_reverse(self):
        self.assertEqual(t.correct("A", 0), True)
        self.assertFalse(t.correct("A", 1))
        self.assertFalse(t.correct("AB", 0))
        self.assertNotIn("expert", t.exam("x", "glass", 1))
