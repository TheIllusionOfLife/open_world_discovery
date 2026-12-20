import unittest
import dissent_onsite as d


class TestStudy(unittest.TestCase):
    def test_holdout(self):
        x = d.case("wine", 1, 200)
        a, b = d.validate(x, 8)
        self.assertEqual(len(a), 2)
        self.assertNotEqual(a, b)
        self.assertEqual(d.validate(x, 8), (a, b))

    def test_order(self):
        self.assertEqual(d.winner([5, 4]), 1)
        self.assertEqual(d.winner([3, 3]), 0)
        self.assertEqual(d.fee(8), 2.75)
