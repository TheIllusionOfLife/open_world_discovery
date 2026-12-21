import unittest
import lever_twins as d


class TestStudy(unittest.TestCase):
    def test_match(self):
        ids, groups = d.choose()
        for a, b in groups:
            self.assertEqual(d.log(a, ids), d.log(b, ids))
            self.assertNotEqual(d.RULES[a], d.RULES[b])

    def test_clue(self):
        self.assertEqual(d.log("E5+", (0, 1, 2)), "000=0 001=1 010=0")

    def test_common(self):
        z = d.audit(lambda t: (0, 1, 2))
        self.assertEqual(z["aware"], z["blind"])
