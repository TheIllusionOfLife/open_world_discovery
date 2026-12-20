import unittest
import lens_pairs as study


class TestStudy(unittest.TestCase):
    def test_pairs(self):
        from lens_world import rows
        from lens_reset import base

        for t in base():
            x = rows(t["i"], 1)
            ids = study.choose(t)
            self.assertEqual(len(set(ids)), 4)
            for a, b in [ids[:2], ids[2:]]:
                self.assertEqual(
                    sum(u != v for u, v in zip(x[a], x[b], strict=True)), 1
                )

    def test_max(self):
        self.assertEqual(
            study.select([(1, 1), (1, 2), (2, 1), (2, 2)], [2, 9, 0, 1]), [1, 3, 0, 2]
        )
