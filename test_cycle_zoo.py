import unittest
import cycle_zoo as study


class TestStudy(unittest.TestCase):
    def test_disjoint(self):
        train, test = study.split()
        self.assertEqual(len(train) + len(test), 101)
        self.assertTrue({a for a, x in train}.isdisjoint({a for a, x in test}))
        self.assertEqual(len(list(study.tasks())), 16380)

    def test_no_target(self):
        for t in study.tasks():
            self.assertEqual(len(set(t)), 4)

    def test_selection(self):
        self.assertEqual(study.select([2, 3, 4, 2]), ("LL", "RL"))

    def test_counts(self):
        self.assertEqual(study.counts([(0, 1, 0, 1), (1, 0, 1, 1)]), [1, 2, 0, 1])
