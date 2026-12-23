import unittest
import transfer_inquiry as t


class Study(unittest.TestCase):
    def test_disagreement(self):
        for i in range(12):
            a, b = t.world(i)
            self.assertNotEqual(a[0], a[1])
            self.assertEqual(b[0], b[1])
            self.assertEqual(t.feedback(i, 0, 1), 1 - t.feedback(i, 0, 0))
            self.assertEqual(t.feedback(i, 1, 0), b[0])

    def test_balance(self):
        self.assertEqual(sum(t.truth(i) for i in range(12)), 6)
        self.assertNotIn("useful", t.lesson(1, 1))
