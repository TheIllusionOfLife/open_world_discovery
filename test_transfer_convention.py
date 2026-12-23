import unittest
import transfer_convention as t


class Study(unittest.TestCase):
    def test_inverse(self):
        for op in "HL":
            for k in range(13):
                for x in range(13):
                    self.assertNotEqual(t.red((op, k), x), t.red(t.inverse((op, k)), x))

    def test_constants(self):
        self.assertFalse(t.ok(("H", 0), ("L", 12)))
        self.assertTrue(t.ok(("H", 12), ("L", 11)))
