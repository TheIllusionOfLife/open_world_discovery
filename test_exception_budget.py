import unittest
import exception_budget as m


class Study(unittest.TestCase):
    def test_dev(self):
        self.assertEqual(m.counts(["010", "011", "101", "110", "0-1", "10-"]), (1, 3))

    def test_budget(self):
        self.assertEqual(m.majority(15, 15), 1)
        self.assertEqual(m.majority(7, 15), 0)
        self.assertAlmostEqual(m.majority(2, 4, 3), 0.5)
        self.assertAlmostEqual(m.majority(3, 5, 3), 0.7)

    def test_control(self):
        self.assertEqual(m.arms(1, 0, 0.2)["target"], 0.2)
        self.assertEqual(m.arms(0, 0, 0.2)["target"], 0)
        self.assertEqual(m.arms(0, 0, 0.2)["reverse"], 0.2)
        self.assertAlmostEqual(m.arms(0, 1, 0.2)["reverse"], 1 - 0.8 * 2 / 7)

    def test_hidden(self):
        self.assertEqual(m.counts(["01-", "--1"]), (0, 0))
        self.assertEqual(m.counts(["011", "100"]), (2, 2))

    def test_rule(self):
        g = dict(uniform=0.001, reverse=0.002, pool=0.001, copy=0.002)
        self.assertTrue(m.accept(g, 0.2))
        self.assertFalse(m.accept(g | {"pool": 0}, 0.05))
        self.assertFalse(m.accept(g, 0.21))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "exception_budget.json").read_text().strip()
        )
