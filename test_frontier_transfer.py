import unittest
import frontier_transfer as m


class Tests(unittest.TestCase):
    def test_novel(self):
        sample = m.packet(1, "test", 10)
        self.assertEqual(len(sample), 10)
        self.assertTrue(
            all(sorted(s) == list("ABC") for panel in sample for s in panel)
        )
        for i, t in enumerate(sample):
            self.assertEqual(m.evaluate("BCA", "BCA", t, "gate", i), 1)
            self.assertNotEqual(m.compile_rule(t, "ABC"), m.compile_rule(t, "BCA"))

    def test_data(self):
        reports = m.history(9, "ABC", [0, 1, 2])
        self.assertEqual(m.solve(reports), ["ABC"])
        self.assertEqual(len(m.solve(reports[:1])), 9)
        self.assertEqual(m.solve([]), list(m.POLICIES))

    def test_no_answer(self):
        self.assertNotIn("answer", str(m.packet(1, "holdout", 1)))
