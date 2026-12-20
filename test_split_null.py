import unittest
import split_null as d


class TestStudy(unittest.TestCase):
    def test_distribution(self):
        self.assertEqual(d.hist(3, 1), [1, 2, 0])
        self.assertEqual(d.hist(4, 2), [1, 4, 1])
        self.assertEqual(d.conv([1, 2, 0], [1, 2, 0]), [1, 4, 4, 0, 0])

    def test_gap(self):
        self.assertEqual(d.tail([1, 1], [1, 1], 1), 0.25)

    def test_patterns(self):
        self.assertEqual(d.rich(["AB", "BA", "AC"]), 2)
