import unittest
import muse_execute as d


class TestStudy(unittest.TestCase):
    def test_branch(self):
        m, y = d.world("direct", 0)

        def invalid(step, z, avail):
            return None

        r = d.play(m, y, invalid)
        self.assertEqual(r["complete"], 0)
        self.assertEqual(r["loss"], 100 * d.mistakes(y, d.IDS) / 24)

    def test_program(self):
        for i in range(8):
            m, y = d.world("manual", i)
            for p in ["BV", "BB", "VV"]:
                r = d.play(m, y, lambda j, z, a: d.pick(m, y, z, a, p[j]))
                self.assertAlmostEqual(r["loss"], d.cost(m, y, p))
                self.assertEqual(r["complete"], 1)

    def test_log(self):
        m, y = d.world("direct", 0)
        t = d.prompt(m, y, [1, 3], [2, 5], None)
        self.assertIn("C:" + m[2][1] + m[2][3], t)
        self.assertNotIn("Saved", t)
        self.assertNotIn("A:", t)
