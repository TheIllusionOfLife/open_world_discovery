import unittest
import split_transfer as d


class TestStudy(unittest.TestCase):
    def test_gate(self):
        m = dict.fromkeys(d.CONTROLS, 10.3)
        m["plain"] = 10
        self.assertTrue(d.passes(m, d.CONTROLS))
        m["machine"] = 10.29
        self.assertFalse(d.passes(m, d.CONTROLS))

    def test_leave(self):
        a = {"plain": list(range(10)), "D": [1], "free_self": [1] * 6}
        b = d.exclude(a, 1)
        self.assertEqual(b["plain"], [0, 1, 4, 5, 6, 7, 8, 9])
        self.assertEqual(b["D"], [1])
        self.assertEqual(len(b["free_self"]), 6)

    def test_budget(self):
        for k in ("cpu", "bike"):
            z = d.make(d.dataset(k, 1), "test")
            self.assertEqual(len(z["loss"]), 12)
            self.assertEqual(len(set(z["ids"])), 20)

    def test_harm(self):
        self.assertEqual(d.parts([1, 2, 4], [3, 2, 1]), [0.666667, 1])

    def test_dedup_requires_same_response(self):
        def row(key, t, v):
            return dict(
                key=key,
                body={"messages": [dict(role="user", content=t)]},
                raw=v,
                reason="stop",
            )

        rows = [row("a", "first", "x"), row("b", "first", "x"), row("c", "other", "x")]
        self.assertEqual(d.distinct_requests(rows), ["a", "c"])
        with self.assertRaises(ValueError):
            d.distinct_requests(rows + [row("d", "other", "z")])

    def test_recorded_design(self):
        report = d.sensitivity()
        self.assertEqual(report["inspector"]["indices"], [0, 1, 2, 3, 6, 8, 9])
        self.assertEqual(report["author"]["indices"], [0, 1, 2, 3, 5])
        self.assertEqual(len(report["selection"]), 6)
