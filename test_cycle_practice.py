import unittest
import cycle_practice as study


class TestStudy(unittest.TestCase):
    def test_train(self):
        cases = list(study.groups())
        self.assertEqual(len(cases), 12)
        self.assertEqual(len({str(c["archive"]) for c in cases}), 12)
        for g in cases:
            self.assertEqual(len(g["archive"]), 6)
            for b in (0, 1):
                self.assertEqual([e[0] for e in g["own"][b]], [b, b])

    def test_score(self):
        self.assertEqual(study.accuracy("LR", "LL"), 0.75)
        self.assertEqual(study.accuracy("LR", "RL"), 0.5)

    def test_no_false_failure(self):
        for g in study.groups():
            for bit, a, y in g["archive"]:
                if a == g["truth"][bit]:
                    self.assertEqual(y, 1)
