import unittest
import probe_field as study


class TestStudy(unittest.TestCase):
    def test_split(self):
        for k, n in [("cpu", 209), ("bike", 731)]:
            chunks = study.split(k)
            self.assertEqual(sum(map(len, chunks)), n)
            groups = [{r[0] for r in p} for p in chunks]
            self.assertEqual(len(set.union(*groups)), sum(map(len, groups)))

    def test_budget(self):
        for k in study.DOMAINS:
            data = study.draw(k, 0, 0)
            self.assertEqual(len(data["base"]), 12)
            self.assertEqual(len(set(sum(data["batches"], []) + data["base"])), 21)
            self.assertEqual(len(data["options"]), 3)

    def test_mae(self):
        self.assertEqual(study.mae([1, 3], [2, 6]), 2)
