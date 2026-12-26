import unittest
import assay_sign as m


class TestSign(unittest.TestCase):
    def test_sign(self):
        self.assertEqual(m.fit([1] * 5, 0, [2] * 5), (2, True))
        self.assertEqual(m.fit([1] * 5, 0, [2] * 5, False), (0, False))
        self.assertEqual(m.fit([0, 1], 0, [0, 0]), (0, False))

    def test_paired(self):
        solo, guided = m.plans(2, m.Random(0))
        self.assertEqual(len(solo), 12)
        for i in range(0, 12, 4):
            self.assertEqual(sorted(solo[i : i + 4]), list(range(4)))
            self.assertEqual(guided[i : i + 4], [2, 2] + solo[i + 2 : i + 4])
