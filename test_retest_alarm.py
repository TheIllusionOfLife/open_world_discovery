import unittest
import retest_alarm as d


class TestStudy(unittest.TestCase):
    def test_trace(self):
        m, y = d.world("unit", 0)
        for r in d.known(m + y):
            log = d.trace(m, y, "000", r)
            self.assertEqual(len(log), 3)
            self.assertIn(r, d.match(d.known(m + y), log))

    def test_mass(self):
        m, y = d.world("unit", 3)
        r = d.known(m + y)[1]
        self.assertAlmostEqual(
            sum(d.weight(r, d.trace(m, y, z), 0.17) for z in d.PATHS), 1
        )

    def test_zero(self):
        t = d.evaluate("unit", 2, 0)
        self.assertEqual(t["old"][0], 0)
        self.assertAlmostEqual(t["old"][1], t["old"][2])

    def test_invariant(self):
        self.assertEqual(
            d.trace(*d.world("unit", 1), "001"),
            d.trace(*d.world("unit", 1), "001", "00000000000"),
        )
