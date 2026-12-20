import unittest
import cycle_portability as study


class TestStudy(unittest.TestCase):
    def test_disagreement(self):
        self.assertEqual(study.resolve(["fixed", "branch"]), "first")
        self.assertEqual(study.resolve(["branch", "branch"]), "branch")
        self.assertEqual(study.resolve([None, None]), "first")

    def test_cost(self):
        values = {"first": 0.7, "fixed": 0.8, "branch": 0.9}
        self.assertAlmostEqual(study.net(["first", "branch"], values, 0.02), 0.79)

    def test_split(self):
        for i in (1, 2, 3):
            a, b = study.fold(i)
            self.assertEqual(len(a) + len(b), 101)
            self.assertTrue(set(a).isdisjoint(b))
