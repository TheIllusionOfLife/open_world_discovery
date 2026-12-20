import unittest
import probe_surface as study


class TestStudy(unittest.TestCase):
    def test_data(self):
        self.assertEqual(len(study.H), 16)
        self.assertEqual(len(study.HOLD), 16)
        self.assertTrue(set(study.HOLD).isdisjoint(study.P))
        self.assertEqual(len(study.cases()), 12)

    def test_identity(self):
        for _, _, ids in study.cases():
            r = study.score(ids, study.P)
            self.assertEqual(r["mse"], 0)
            self.assertEqual(r["unique"], 1)

    def test_budget(self):
        self.assertEqual(study.parse("01 21 XY 12"), [(0, 1), (2, 1), None])
