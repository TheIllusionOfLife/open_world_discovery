import unittest
import forge_witness as d


class TestStudy(unittest.TestCase):
    def test_regret(self):
        r = dict(x=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 1]], e=[7, 3, 4])
        self.assertEqual(d.example("D", [r]), (0, 0, 1))
        self.assertIn("7.00", d.note(r, 0, 1))
        self.assertNotEqual(d.note(r, 0, 1), d.note(r, 0, 1, True))

    def test_fallback(self):
        self.assertEqual(d.valid("?", "C"), "C")
        self.assertEqual(d.valid("T+C", "C"), "T+C")
