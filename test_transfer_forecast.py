import unittest
import transfer_forecast as t


class Study(unittest.TestCase):
    def test_balance(self):
        self.assertEqual(sum(t.panel(i)[3] for i in range(12)), 6)
        for i in range(12):
            a, b = t.panel(i)[1]
            self.assertNotEqual(a[0], a[1])
            self.assertEqual(b[0], b[1])

    def test_invalid(self):
        self.assertIsNone(t.decode("AB", 0))
        self.assertEqual(t.decode("B", 1), 0)

    def test_reuse(self):
        self.assertEqual(t.integrity()["same_u"], 12)
        self.assertEqual(t.integrity()["same_note"], 12)
        self.assertEqual(t.integrity()["truncated"], 0)

    def test_completion(self):
        self.assertTrue(t.passes([24, 22, 22]))
        self.assertFalse(t.passes([24, 24, 21]))
        self.assertFalse(t.complete(dict(reason="length", seconds=1, raw="A")))
        self.assertFalse(t.complete(dict(reason="stop", seconds=1, raw="AC")))
