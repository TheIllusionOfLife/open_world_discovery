import unittest
import lever_revision as d


class TestStudy(unittest.TestCase):
    def test_points(self):
        for a, b in d.PAIRS:
            x, y = d.points(a, b)
            self.assertGreater(x, 2)
            self.assertEqual(d.RULES[a][x], d.RULES[b][x])
            self.assertNotEqual(d.RULES[a][y], d.RULES[b][y])

    def test_blind(self):
        p, q = d.question(0, "E", "same")
        self.assertEqual(set(q.values()), set("EQ"))
        self.assertIn(d.story(0, "E"), p)

    def test_machine(self):
        for a, b in d.PAIRS:
            x, y = d.points(a, b)
            self.assertEqual(d.filter_pair(a, b, "Q", x, d.RULES[a][x]), "Q")
            self.assertEqual(d.filter_pair(a, b, "Q", y, d.RULES[a][y]), "E")
