import unittest
import cycle_baselines as study


class TestStudy(unittest.TestCase):
    def test_reference(self):
        from frontier_laws import lab

        x = study.bounds(lab("circuit", "dev/0"))
        self.assertEqual(x["fixed"], 19 / 24)
        self.assertEqual(x["adaptive"], 21 / 24)

    def test_duplicated_probes(self):
        self.assertEqual(study.bounds(["0000", "1111"])["random"], 1)

    def test_impossible_reading(self):
        self.assertEqual(study.hits(["0000", "0001"], 0, 1, 2), 1)
