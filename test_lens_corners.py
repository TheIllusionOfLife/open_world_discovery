import unittest
import lens_corners as study


class TestStudy(unittest.TestCase):
    def test_tables(self):
        from lens_world import rows

        x = rows(0, 1)
        tables = study.tables(x)
        self.assertEqual(len(tables), 6)
        e = [r[1] * r[3] for r in x]
        self.assertEqual(study.select(x, e), tables[4])
        for ids in tables:
            self.assertEqual(len(set(ids)), 4)
            self.assertEqual(
                sum(len(set(col)) == 2 for col in zip(*(x[j] for j in ids))), 2
            )
