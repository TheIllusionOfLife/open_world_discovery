import unittest
import transfer_learn as t


class Study(unittest.TestCase):
    def test_frozen(self):
        d = t.train([([(1, 2, 0), (0, 1, 0), (0, 1, 0)], 0)])
        old = d.copy()
        self.assertGreater(d[1, 2, 0], d[0, 1, 0])
        self.assertEqual(t.select(d, [(9, 9, 9)] * 3), [0.5] * 3)
        self.assertEqual(old, d)

    def test_identity(self):
        a = [(1, 1), (1, 0)]
        self.assertEqual(t.features(a, [(0, 1)])[1], (1, 0, 0))
