import unittest
import encore_accounts as d


class TestStudy(unittest.TestCase):
    def test_archive(self):
        a = d.evaluate(d.archived("stories"), "gemma", 128)
        self.assertEqual((a["stable"], a["total"]), (5, 14))

    def test_summary(self):
        v = [{"E": ["E", "E"], "Q": ["Q", "Q"]}, {"E": ["E", "Q"], "Q": [None, "Q"]}]
        a = d.count(v)
        self.assertEqual((a["stable"], a["total"], a["pairs"]), (2, 6, 1))

    def test_evidence(self):
        for k, t in d.RULES.items():
            self.assertEqual(d.properties(t), [k[0] == "Q"] * 6)
