import unittest
import probe_adopt as study


class TestStudy(unittest.TestCase):
    def test_loo(self):
        from probe_field import draw

        d = draw("cpu", 0, 1)
        x = study.loo("cpu", d["base"], d["batches"][0])
        self.assertEqual(len(x), 12)
        self.assertTrue(all(len(t) == 2 for t in x))

    def test_reject(self):
        self.assertEqual(study.cost(False, 117), 100)
        self.assertEqual(study.cost(True, 117), 117)

    def test_exclusion(self):
        self.assertNotIn(1, study.neighbors([0, 1, 3, 5], 1, [2, 0, 4, 3, 3, 4]))
