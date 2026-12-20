import unittest
import dissent_neighbors as d


class TestStudy(unittest.TestCase):
    def test_decode(self):
        self.assertEqual(d.decode("A1, B3"), [0, 6])
        self.assertEqual(d.decode("Q1 D2"), [13])
        self.assertEqual(d.decode("C3 C3"), [10, 10])

    def test_prescribed(self):
        for h in range(16):
            self.assertEqual(d.loss(h, [h ^ 1, h ^ 4], "vote"), 0.1)
