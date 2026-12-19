import unittest
import frontier_questions as m


class Tests(unittest.TestCase):
    def test_feedback(self):
        r = m.lab("circuit", 2)
        v = m.values(r)
        self.assertIn("regret 0.000", m.feedback(r, "ABC"[v.index(max(v))]))
        self.assertNotIn("regret", m.table(r))

    def test_decisions(self):
        self.assertEqual(
            m.rate([dict(misses=2, ask="A"), dict(misses=0, ask="B")]),
            dict(repeated=1, single_or_none=0),
        )
        self.assertIsNone(m.rate([])["repeated"])
