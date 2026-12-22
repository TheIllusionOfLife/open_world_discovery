import unittest
import after_labels as study


class TestStudy(unittest.TestCase):
    def test_information_order(self):
        for r in list(study.inputs().values())[:3]:
            z = study.bounds(r)
            for a, b in zip(study.LEVELS, study.LEVELS[1:]):
                self.assertLessEqual(z[a], z[b] + 1e-10)

    def test_perfect_label(self):
        r = [((0, 0, 1), 0, 1), ((0, 0, 1), 1, 3)]
        self.assertAlmostEqual(study.prob(r, (0, 0, 1)), 0.75)

    def test_partition(self):
        h = list(study.inputs().values())[0]
        models = study.models(h)
        self.assertTrue(all(study.distance(x, models[0]) == 0 for x in models))
        self.assertGreater(len(models), 1)
