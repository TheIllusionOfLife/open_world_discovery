import unittest
import forge_switch as d


class TestStudy(unittest.TestCase):
    def test_policy(self):
        self.assertEqual(d.pay(10, 20, 0.1, 5), [1, 18, 5])
        self.assertEqual(d.pay(10, 20, 0.5, 1), [5, 10, 1])

    def test_decode(self):
        self.assertEqual(d.parse("O N T X")[:4], [0, 1, 2, 0])
        self.assertEqual(len(d.parse("")), 9)

    def test_costs(self):
        self.assertTrue(all(t > 0 for t in d.costs(2, 8, "train")))

    def test_strict(self):
        self.assertIsNone(d.strict("DECISIONT"))
        self.assertIsNone(d.strict("ONT"))
        self.assertEqual(d.strict("O N T O N T O N T"), [0, 1, 2] * 3)
        self.assertIsNone(d.strict("T" * 10))
