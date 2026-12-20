import unittest
import lens_world as study


class TestStudy(unittest.TestCase):
    def test_swap(self):
        for i in range(12):
            self.assertTrue(set(study.active(i)).isdisjoint(study.active(i + 12)))
            self.assertEqual(study.domain(i), study.domain(i + 12))
            self.assertEqual(list(map(len, study.parts(i))), [180, 81, 240])

    def test_groups(self):
        for i in range(24, 32):
            parts = study.parts(i)
            self.assertEqual(sum(map(len, parts)), 392 if i < 28 else 1599)
            groups = [set(row[:-1] for row in rows) for rows in parts]
            self.assertEqual(sum(map(len, groups)), len(set.union(*groups)))
            self.assertEqual(parts[2], study.parts(i // 4 * 4)[2])

    def test_linear(self):
        self.assertEqual(study.loss(0, "0"), study.loss(0, "w"))
        with self.assertRaises(ValueError):
            study.loss(1, "p")
