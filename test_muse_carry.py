import unittest
import muse_carry as d


class TestStudy(unittest.TestCase):
    def test_bundle(self):
        p = d.bundle()
        self.assertEqual(len(p), 6)
        self.assertEqual(sum(r["valid"]["personal"] for r in p), 4)
        self.assertTrue(all(r["plans"]["reset"] == "BB" for r in p))

    def test_frozen(self):
        p = d.bundle()
        vals = {a: [i, i + 3] for i, a in enumerate(d.POLICIES)}
        z = d.summary(p, vals)
        self.assertEqual(z["personal"]["adaptive_gain"], 3)

    def test_invariance(self):
        self.assertEqual(d.table(2), d.table(2))
