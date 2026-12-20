import unittest
import dissent_field as d


class TestStudy(unittest.TestCase):
    def test_split_and_budget(self):
        for k in d.DEV:
            parts = d.split(k)
            self.assertEqual(len(parts), 5)
            groups = [{d.group(k, x) for x in p} for p in parts]
            self.assertEqual(sum(map(len, groups)), len(set.union(*groups)))
            x = d.draw(k, 1, 0)
            self.assertEqual(len(set(x["base"] + sum(x["batches"], []))), 21)
            self.assertEqual(len(x["options"]), 3)

    def test_effects(self):
        z = d.compare([90, 96, 108], [[1, 0, 2, 4], [2, 1, 3, 0], [0, 2, 4, 1]])
        self.assertEqual(
            (z["uniform"], z["oracle"], z["spread"], z["turn"]), (98, 90, 108, 90)
        )

    def test_nearest(self):
        self.assertEqual(d.near([2, 1, 1, 4], [3, 2, 1, 0], 2), [1, 2])
