import unittest
import dissent_recipe as d


class TestStudy(unittest.TestCase):
    def test_apply(self):
        self.assertEqual(d.execute(4, [1, 4]), [5, 0])
        self.assertEqual(d.execute(8, [0, 5]), [8, 13])

    def test_held(self):
        self.assertEqual(len(d.TEST), 12)
        self.assertFalse(set(d.TRAIN) & set(d.TEST))
        self.assertEqual(set(d.book(0)), set("ABCDEFG"))

    def test_record(self):
        self.assertEqual(d.parse("C A", dict(C=4, A=1)), [4, 1])
        self.assertEqual(d.parse("C !", dict(C=4)), [4])

    def test_contiguous(self):
        self.assertEqual(d.compact("AC", dict(A=5, C=1)), [5, 1])
        self.assertEqual(d.compact("B1 C2", dict(B=0, C=1)), [])
