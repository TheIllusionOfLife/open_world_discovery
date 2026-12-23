import unittest
import transfer_exposure as t


class Study(unittest.TestCase):
    def test_budget(self):
        q, f, a, b, c = t.data(4)
        self.assertEqual(sum(x == f for x, y in c), 20)
        self.assertEqual(len(a + b), 30)
        self.assertEqual(len(t.publish(c)), 12)

    def test_noleak(self):
        self.assertEqual(t.data(5), t.data(5))
