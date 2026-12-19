import unittest
import frontier_laws as m


class Tests(unittest.TestCase):
    def test_simulator(self):
        self.assertEqual(m.cell(204, 1), 1)
        self.assertEqual(m.cell(204, 2), 0)
        self.assertEqual(m.cell(255, 0), 1)
        for f in m.FAMILIES:
            x = m.lab(f, "unit")
            self.assertEqual(len(set(x)), 6)
            self.assertEqual(len(x[0]), 7)
            self.assertEqual(x, m.lab(f, "unit"))

    def test_precommit(self):
        rows = ["0000000", "0100000", "1001111", "1101111"]
        self.assertEqual(m.value(rows, 0), 1)
        self.assertEqual(m.value(rows, 1), 0.5)
        self.assertEqual(m.forecast(rows, 1, 1), "0000")
        self.assertEqual(m.value(rows, 2), 0.5)

    def test_oracle_bound(self):
        for i in range(20):
            r = m.lab("cell", i)
            self.assertGreaterEqual(min(m.values(r)), m.value(r, None))
