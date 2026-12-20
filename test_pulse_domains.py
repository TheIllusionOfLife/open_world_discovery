import unittest
import pulse_domains as study


class TestStudy(unittest.TestCase):
    def test_isolate(self):
        for i in study.IDS:
            parts = study.parts(i)
            keys = [{study.group(i, r) for r in p} for p in parts]
            self.assertEqual(len(set.union(*keys)), sum(map(len, keys)))
            self.assertEqual(sum(map(len, parts)), 1503 if i < 4 else 308)
            self.assertEqual(parts[2], study.parts(i // 4 * 4)[2])

    def test_scale(self):
        for i in (0, 4):
            x = study.rows(i)[0]
            for col in zip(*x):
                self.assertAlmostEqual(min(col), 1)
                self.assertAlmostEqual(max(col), 2)

    def test_constant(self):
        self.assertAlmostEqual(study.loss(0, "0"), study.loss(0, "c"))
        with self.assertRaises(ValueError):
            study.loss(0, "a")
