import unittest
import lever_field as d


class TestStudy(unittest.TestCase):
    def test_tie(self):
        self.assertEqual(d.cut([0, 1, 1, 1]), 0.5)
        self.assertIsNone(d.cut([1, 1]))

    def test_fit(self):
        train = [((0, 0), 0), ((0, 1), 1), ((1, 1), 1)]
        self.assertEqual(d.fit(train, (0, 1)), "0101")
        self.assertEqual(d.fit(train, (0,)), "01")

    def test_sizes(self):
        self.assertEqual(sum(map(len, d.parts("cpu"))), 209)
        self.assertEqual(sum(map(len, d.parts("bike"))), 731)

    def test_unseen(self):
        self.assertEqual(d.predict((0, 1), "1000", (0, 1)), 0)
