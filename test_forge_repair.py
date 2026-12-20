import unittest
import forge_repair as d


class TestStudy(unittest.TestCase):
    def test_real(self):
        r = d.cohort()[0]
        h = r["h"]
        e = r["plans"]["cross"]
        j = d.conflict(h, e)
        self.assertIn(j, d.QS)
        self.assertNotEqual(d.vector(e)[j], d.laws()[h][j])

    def test_enumerator(self):
        for r in d.cohort():
            self.assertIn(r["u"], d.pool(r["h"]))
