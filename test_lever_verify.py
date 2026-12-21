import unittest
import lever_verify as d


class TestStudy(unittest.TestCase):
    def test_repeat(self):
        self.assertAlmostEqual(d.vote_error(0.1), 0.028)

    def test_prior(self):
        w = d.prior("E5+", "Q2")
        self.assertAlmostEqual(sum(w.values()), 1)
        self.assertEqual(w["Q2"], 0.2)

    def test_choice(self):
        z = d.trial(0, 0)
        self.assertLessEqual(z["mixed"]["optimal"], z["mixed"]["random"] + 1e-10)
        self.assertLessEqual(z["mixed"]["optimal"], z["mixed"]["saved"] + 1e-10)

    def test_id(self):
        self.assertEqual(d.trial(0, 1), d.trial(0, 1))
