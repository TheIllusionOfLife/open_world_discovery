import unittest
import dissent_incident as d


class TestStudy(unittest.TestCase):
    def test_source(self):
        for r in d.read("scout")["records"]:
            a = d.incident(r)
            self.assertIn(a["id"], r["train"])
            self.assertFalse(set(a["broken"]) & set(a["changed"]))

    def test_badges(self):
        self.assertEqual(d.bits([2, 1]), "0001 0010")
        self.assertEqual(d.bits([]), "none")

    def test_unseen(self):
        rows = d.read("scout")["records"]
        for r in rows:
            a = d.alternative(r, rows)
            self.assertNotEqual(a, d.incident(r))
            self.assertNotIn(a["id"], r["test"])
