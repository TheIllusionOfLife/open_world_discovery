import unittest
import forge_bias as d


class TestStudy(unittest.TestCase):
    def test_holdout(self):
        rs = d.data()
        tr, te = d.partition(rs, "auto", 2)
        self.assertEqual((len(tr), len(te)), (192, 32))
        self.assertTrue(all(t["k"] != "auto" and t["p"] != 2 for t in tr))

    def test_account(self):
        self.assertEqual(d.parts([2, 4, 0]), [0, 2])
        self.assertEqual(d.parts([-3, 0, 3]), [1, 1])

    def test_zero(self):
        self.assertEqual(d.propose([0, 0, 0]), "C")
