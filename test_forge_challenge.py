import unittest
import forge_challenge as d


class TestStudy(unittest.TestCase):
    def test_separate(self):
        self.assertEqual(d.count([1, 1], [0, 1, 0]), 2)
        self.assertEqual(d.count([0, 1], [1, 1]), 0)

    def test_states(self):
        qs = [1, 11, 13, 15]
        ss = d.cases(qs)
        self.assertEqual(len(ss), 4)
        for r in ss:
            self.assertFalse(set(r["opts"]) & set(qs))
