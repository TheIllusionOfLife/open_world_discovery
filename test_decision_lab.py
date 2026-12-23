import unittest
import decision_lab as d


class Design(unittest.TestCase):
    def test_distinct(self):
        for i in range(12):
            b = d.board("pilot", i)
            self.assertNotIn(b.target, b.probes)
            self.assertNotEqual(b.outputs(b.target)[0], b.outputs(b.target)[1])
            self.assertEqual(
                [a for a, p in enumerate(b.probes) if len(set(b.outputs(p))) == 2],
                [b.key],
            )

    def test_balance(self):
        b = [d.board("pilot", i) for i in range(12)]
        self.assertEqual(
            [sum(getattr(x, k) for x in b) for k in ("key", "hidden", "answer")],
            [6] * 3,
        )

    def test_status(self):
        self.assertFalse(d.valid("0 1", 4))
        self.assertTrue(d.valid("1011", 4))
        self.assertFalse(d.valid("A", 1))
