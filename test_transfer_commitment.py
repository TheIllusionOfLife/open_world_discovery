import unittest
import transfer_commitment as t


class Study(unittest.TestCase):
    def test_boundaries(self):
        self.assertTrue(t.red(("H", 12), 12))
        self.assertFalse(t.red(("L", 8), 9))
        self.assertIsNone(t.decode("H13"))
        self.assertIsNone(t.decode("H12."))
        self.assertFalse(t.red(None, 12))

    def test_erm(self):
        p = t.erm([(0, 1), (11, 1), (12, 0)])
        self.assertEqual(p, ("H", 12))

    def test_enum(self):
        self.assertEqual(t.decode_json('"H12"'), ("H", 12))
        self.assertIsNone(t.decode_json('"L13"'))
        self.assertIsNone(t.decode_json("H11"))
