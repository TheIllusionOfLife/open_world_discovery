import unittest
import retest_repair as d


class TestStudy(unittest.TestCase):
    def test_repair(self):
        log = {1: "0", 0: "0"}
        self.assertEqual(d.suspect(["100", "101", "010"], log), 0)
        self.assertEqual(d.flip(log, 0), {1: "0", 0: "1"})
        self.assertEqual(log[0], "0")

    def test_rates(self):
        for a in [0.01, 0.2]:
            self.assertAlmostEqual(d.recheck("0", "0", a), a)
            self.assertAlmostEqual(d.recheck("1", "0", a), 1 - a)

    def test_clean(self):
        t = d.evaluate("clean", 3, 0)
        self.assertEqual(t["old"], [0] * len(t["old"]))
        self.assertEqual(len(set(t["new"][1:])), 1)
