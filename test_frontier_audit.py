import unittest
import frontier_audit as m


class Tests(unittest.TestCase):
    def test_independent_equations(self):
        for law in ["2*x*x+3*x", "1*x*y+5*y", "1*min(x,y)+2*x", "3*max(x,y)+1*y"]:
            self.assertEqual(m.expected(law), list(m.outputs(law, m.TEST)))

    def test_denominator(self):
        self.assertEqual(m.audit_case("2*x*x+3*x", m.expected("2*x*x+3*x")), 1)
        with self.assertRaises(ValueError):
            m.audit_case("2*x*x+3*x", [2])

    def test_exhaustive(self):
        for col in range(3):
            self.assertEqual(sorted(p[col] for p in m.ORDERS), [0, 0, 1, 1, 2, 2])
