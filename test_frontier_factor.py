import unittest
import frontier_factor as m


class Tests(unittest.TestCase):
    def test_contrasts(self):
        self.assertEqual(
            m.effects(dict(C1=1, C2=3, C3=2, C4=8)),
            dict(history=4, size=3, interaction=4),
        )

    def test_prior(self):
        self.assertNotIn("?", m.packet(401, "C2"))
        self.assertEqual(m.packet(401, "C3").count("?"), 3)
        self.assertEqual(m.packet(401, "C4"), m.packet(401, "C2"))
