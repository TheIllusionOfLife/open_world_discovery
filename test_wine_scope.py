import unittest
from pathlib import Path

import wine_scope as w


class Rules(unittest.TestCase):
    def test_disjoint_allocations(self):
        groups, witness = w.blocks()
        seen = set()
        self.assertEqual(len(groups), 10)
        for p in groups + [witness]:
            for side in p:
                self.assertEqual(
                    list(map(len, side)),
                    [8, 4, 4, 8, 12] if p is witness else [16, 6, 6, 16, 20],
                )
                for rows in side:
                    for a, b in rows:
                        for row in (a, b):
                            self.assertEqual(len(row), 11)
                            self.assertNotIn(row[:10], seen)
                            seen.add(row[:10])
        self.assertEqual(len(seen), 2704)

    def test_ties_direction_and_forbidden_target(self):
        self.assertEqual(w.credit((1, 0, -1), 0, (1, 1)), 1)
        self.assertEqual(w.credit((1, 0, -1), 1, (0, 1)), 1)
        self.assertEqual(w.credit((1, 0, -1), 0, (2, -1)), 2)
        pairs = [((1, 0, -1), (0, 0, 0))]
        self.assertEqual(w.fit(pairs), [(2, -1), (0, 1), (0, -1)])
        self.assertEqual(w.decide([2, 1, 3], [1, 2, 3]), ([True, False, False], False))

    def test_eval_not_used_to_select(self):
        block = w.blocks()[1]
        donor = block[0][0]
        a = w.evaluate(donor, block[1])
        local = block[1]._replace(test=[((0,) * 11, (0,) * 11)] * 12)
        b = w.evaluate(donor, local)
        self.assertEqual(a["rules"], b["rules"])
        self.assertEqual(a["adopt"], b["adopt"])
        self.assertTrue(all(score == 132 for score in b["credits"].values()))


class Evidence(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(
            w.render(), Path("evidence/wine_scope.json").read_text().strip()
        )
