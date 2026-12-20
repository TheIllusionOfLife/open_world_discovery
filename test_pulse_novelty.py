import unittest
import pulse_novelty as study


class TestStudy(unittest.TestCase):
    def test_distinct(self):
        self.assertEqual(study.distinct([[0, 1], [0, 1.000001], [1, 0]]), 2)

    def test_identical(self):
        self.assertEqual(study.distinct([[0], [0]]), 1)

    def test_cards(self):
        self.assertEqual(len(set(study.CARDS)), 4)
        for x in study.CARDS:
            self.assertGreater(len(x.split()), 18)
