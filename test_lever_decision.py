import unittest
import lever_decision as d


class TestStudy(unittest.TestCase):
    def test_weight(self):
        a, b = d.PAIRS[0]
        self.assertEqual(d.weights((a, b), "E", 0.8)[0], 0.8)
        self.assertEqual(d.weights((a, b), None, 0.95), [0.5, 0.5])
        self.assertEqual(d.weights(("Q1", "Q2"), "E", 1), [0.5, 0.5])

    def test_decision(self):
        a, b = d.PAIRS[0]
        z = d.decide((a, b), "E", 1, [1] * 8)
        self.assertIsNone(z[0])
        q, h = d.decide((a, b), None, 0.5, [1] * 8)
        self.assertIsNotNone(q)
        self.assertNotEqual(d.RULES[a][q], d.RULES[b][q])

    def test_uniqueness(self):
        self.assertEqual(d.decide(("E5+",), "Q", 0.9, [1] * 8), (None, ["E5+"]))

    def test_tie(self):
        self.assertEqual(d.winner({0.8: 1, 0.5: 1}), 0.5)
