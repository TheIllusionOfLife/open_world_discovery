import unittest
import shake_audit as study


class TestStudy(unittest.TestCase):
    def test_group_rows(self):
        self.assertEqual(study.pack([1, 2, 3], ["a", "b", "a"]), [(10, 2), (4, 1)])

    def test_rmse(self):
        pairs = [[(9, 1), (16, 1)]]
        self.assertEqual(study.reweight(pairs, [0, 0]), 3)
        self.assertEqual(study.reweight(pairs, [1, 1]), 4)

    def test_cost(self):
        ledger, _ = study.ledger()
        self.assertEqual(sum(r["calls"] for r in ledger.values()), 240)

    def test_verify(self):
        with self.assertRaises(ValueError):
            study.check("incorrect", 1, 2)
