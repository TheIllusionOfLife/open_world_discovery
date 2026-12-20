import unittest
import split_outside as d


class TestStudy(unittest.TestCase):
    def test_sizes(self):
        for h, o, *_ in d.panels():
            a, b = d.pools(o)
            self.assertEqual((len(a), len(b)), (4, 4))
            self.assertTrue(all(d.f(v, next(iter(o))) for v in a + b))

    def test_inference(self):
        self.assertEqual(d.predict(["AB", "AC"], "11000"), 0)
        self.assertEqual(d.loss(["AB"], "AB", None), (0, False))
        self.assertEqual(d.loss(["AB"], "AC", "11000"), (0.25, True))

    def test_optimal(self):
        for h, o, *_ in d.panels():
            a, b = d.pools(o)
            self.assertLessEqual(d.risk(a, a, d.best(a)), d.risk(a, a, None))
