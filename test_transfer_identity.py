import unittest
import transfer_identity as t


class Study(unittest.TestCase):
    def test_order(self):
        a = t.panel(0)
        self.assertEqual(len(set(a)), 3)
        self.assertEqual(t.rotate(a)[-1], a[0])
