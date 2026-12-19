import unittest
import frontier_world as m


class Tests(unittest.TestCase):
    def test_two_branches(self):
        w = m.world("parity", 1, "BCA")
        self.assertEqual(m.play(w, "BCA"), 1)
        self.assertLess(m.play(w, "BAA"), 1)
        self.assertEqual(len(w["targets"]), 16)
        self.assertEqual(set(w["first"]), set("ABC"))

    def test_forecast(self):
        t = [[0, 1], [0, 0], [1, 1], [1, 0]]
        self.assertEqual(m.predict(t, [0, 1]), [0, 0])
        self.assertEqual(m.predict(t, [2, 3]), [1, 0])

    def test_gate(self):
        w = m.world("gate", 12, "ABC")
        self.assertLess(m.fixed(w), m.play(w, "ABC"))
        self.assertEqual(m.world("gate", 12, "ABC"), w)
        self.assertRaises(ValueError, m.world, "unknown", 1, "ABC")
