import unittest
import transfer_selection as t


class Study(unittest.TestCase):
    def test_match(self):
        q, a, p = t.lab(2)
        self.assertEqual(len(a), 6)
        self.assertEqual(len(p), 24)
        self.assertEqual(len(t.publish(p)), 12)
        self.assertGreaterEqual(
            sum(y for _, y in t.publish(p)), sum(y for _, y in p[:12])
        )

    def test_tie(self):
        self.assertAlmostEqual(t.utility([0.85, 0.55, 0.55], []), 0.65)
