import unittest
import transfer_switchback as t


class Study(unittest.TestCase):
    def test_exchange(self):
        for i in range(12):
            a = t.grid(i, 0)
            b = t.grid(i, 1)
            self.assertEqual(a[0][1], b[1][1])
            self.assertEqual(a[0][0], a[1][0])
            self.assertNotEqual(b[1][0], b[1][1])
            self.assertEqual(b[0][0], b[0][1])
