import unittest
import lever_library as d


class TestStudy(unittest.TestCase):
    def test_unique(self):
        self.assertEqual(len(d.RULES), 14)
        self.assertEqual(len(set(d.RULES.values())), 14)

    def test_correct(self):
        self.assertEqual(d.RULES["E5+"], d.EDGE)
        self.assertEqual(d.RULES["Q0"], d.VOTE)

    def test_candidates(self):
        self.assertEqual(len(d.matches(d.TABLES, d.EDGE, [0, 3, 5])), 32)
        self.assertEqual(d.matches(list(d.RULES.values()), d.VOTE, range(8)), [d.VOTE])

    def test_selection(self):
        for t in d.RULES.values():
            self.assertEqual(len(d.sample(t, 3)), 3)
