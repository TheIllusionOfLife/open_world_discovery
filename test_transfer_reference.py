import unittest
import transfer_reference as t


class Study(unittest.TestCase):
    def test_assignment(self):
        self.assertEqual(t.maps([0, 1, 2, 3], [3, 1, 2, 0]), [(3, 1, 2, 0)])
        self.assertEqual(len(t.maps([1] * 4, [1] * 4)), 24)

    def test_noise_free(self):
        r = t.Random(3)
        a, b, m = t.refs(r, 0, 32)
        self.assertIn(tuple(m), t.maps(a, b))

    def test_tie(self):
        self.assertEqual(t.preferred([[0, 1], [1, 0]]), 0)
