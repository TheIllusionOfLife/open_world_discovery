import unittest
import assay_migration as m
from assay_advice import partition


class Migration(unittest.TestCase):
    def test_rewrite_only_at_four_wins(self):
        counts = [[16, 19, 17, 18], [10, 14, 14, 0], [20, 20, 17, 16], [4, 3, 0, 1]]
        self.assertEqual(m.revise(counts, (0, 0, 2, 2)), (0, 1, 2, 0))

    def test_foreign_uses_no_local_outcomes(self):
        for c in m.COLORS:
            peer, train, held = m.panels(c)
            self.assertEqual(len(train), 384)
            self.assertEqual(len(held), len(partition(c)[3]))
            self.assertEqual(
                m.foreign(c),
                m.best(m.matrix(m.panels(m.COLORS[1 - m.COLORS.index(c)])[0])),
            )

    def test_effect_by_score_not_action(self):
        self.assertEqual(
            m.changes([(1, 0.5, 0.5, 0)] * 4, (0, 1, 2, 3), (1, 2, 2, 0)),
            dict(repaired=1, damaged=1, tied=1, kept=1),
        )

    def test_distinct_targets(self):
        self.assertEqual(m.TARGETS, (2, 1, 9, 11))
        self.assertTrue(set(m.TARGETS).isdisjoint(m.TESTS))
