import unittest
import assay_queries as q


class QueryTest(unittest.TestCase):
    def test_teacher_minority_vs_even_split(self):
        rows = [(1, 1, 1, 1), (1, 0, 0, 0), (1, 0, 1, 0)] * 4
        order = list(reversed(range(12)))
        a = q.queries(rows, 0, order)
        self.assertEqual(a["targeted"][:4], [10, 7, 4, 1])
        self.assertEqual(a["split"][:4], [11, 8, 5, 2])
        self.assertEqual(a["uniform"], order[:8])
        for values in a.values():
            self.assertEqual(len(set(values)), 8)

    def test_prediction_input_excludes_goal_values(self):
        ref, _, rows, _ = q.partition("white")
        blank = [
            tuple(-1 if j in q.TARGETS else v for j, v in enumerate(r)) for r in rows
        ]
        self.assertEqual(q.votes(ref, rows, 1), q.votes(ref, blank, 1))

    def test_update_uses_queries_only(self):
        panels = [(1, 1, 0, 0)] * 8 + [(0, 0, 0, 1)] * 24
        self.assertEqual(q.update(panels, range(8), 1), 1)
        self.assertEqual(q.update(panels, range(8), 3), 0)
        self.assertEqual(q.update(panels, range(32), 1), 3)
