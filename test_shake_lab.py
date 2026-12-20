import unittest
import shake_lab as study


class TestStudy(unittest.TestCase):
    def test_no_overlap(self):
        rows = study.data()
        self.assertEqual(len(rows), 1030)
        for i in range(8):
            parts = study.split(i)
            self.assertEqual(sum(map(len, parts)), 1030)
            keys = [{study.mix(r) for r in p} for p in parts]
            self.assertEqual(len(set.union(*keys)), sum(map(len, keys)))

    def test_arithmetic_only(self):
        a = study.data()[0]
        self.assertAlmostEqual(study.feature("c/w", a), 540 / 162)
        for expr in [
            "open('x')",
            "c.__class__",
            "y",
            "1/0",
            "w**1000",
            "1e999",
            "c#comment",
        ]:
            with self.assertRaises(ValueError):
                study.feature(expr, a)

    def test_projection(self):
        x = [-2.0, -1.0, 0.0, 1.0, 2.0]
        target = [v * v + v for v in x]
        fit = study.residual(target, [[1.0] * 5, x, [v * v for v in x]], 4)
        self.assertLess(max(map(abs, fit)), 1e-8)

    def test_only_train(self):
        for actual, expected in zip(
            study.residual([1, 3, 100], [[1] * 3], 2), [-1, 1, 98], strict=True
        ):
            self.assertAlmostEqual(actual, expected)

    def test_no_change_for_redundant_term(self):
        self.assertEqual(study.evaluate(0, "c"), study.evaluate(0, "0"))
