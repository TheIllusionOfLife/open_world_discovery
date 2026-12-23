import unittest
import transfer_access as t


class Study(unittest.TestCase):
    def test_split(self):
        for f in t.FAMILIES:
            for i in range(12):
                d = t.device(f, i)
                self.assertFalse(set(d.test) & set(d.past + d.local))
                self.assertEqual(len(set(d.test + d.past)), 14)
                self.assertEqual(len(set(d.local)), 8)
                self.assertEqual(d.local[:2], (0, 15))

    def test_vote(self):
        self.assertEqual(t.accuracy([(0, 0), (1, 0)], (1, 0), [0, 1]), 0.75)

    def test_shift(self):
        d = t.device("pair", 3)
        self.assertTrue(all(d.old[x] != d.new[x] for x in (3, 15)))
        self.assertTrue(t.fit(t.rules("pair"), d.old, d.local))
