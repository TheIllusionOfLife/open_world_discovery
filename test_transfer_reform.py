import unittest
import transfer_reform as t


class Study(unittest.TestCase):
    def test_pairing(self):
        r = list(t.labs(0, "z", "train", 2))
        q, a, b, c, y = r[0]
        self.assertEqual(t.message(c, "random"), c[:12])
        self.assertEqual(len(y), 3)
        self.assertEqual(r, list(t.labs(0, "z", "train", 2)))

    def test_frozen(self):
        self.assertEqual(t.learn(1, "z", "selected", 8), t.learn(1, "z", "selected", 8))
