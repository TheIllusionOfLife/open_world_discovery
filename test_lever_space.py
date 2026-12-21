import unittest
import lever_space as d


class TestStudy(unittest.TestCase):
    def test_projection(self):
        self.assertEqual(d.TAPS, ["00001111", "00110011", "01010101"])
        self.assertEqual(len(set(d.TABLES)), 256)

    def test_inverse(self):
        w = [1] * 128
        self.assertEqual(d.direct(w, d.VOTE, "11101000"), 1)
        self.assertEqual(d.cost(w, d.VOTE, "GLR", "11101000"), 0)

    def test_count(self):
        z = d.evaluate([1] * 128, d.EDGE)
        self.assertEqual(z["perfect"], 1)
        self.assertEqual(z["decoded_perfect"], 2)
        self.assertEqual(z["random"], 0.5)
