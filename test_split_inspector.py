import unittest
import split_inspector as d


class TestStudy(unittest.TestCase):
    def test_read(self):
        self.assertEqual(d.parse("00000 11111"), ["00000", "11111"])
        for t in ["", "00000", "00000 11111 extra", "12345 12345"]:
            self.assertIsNone(d.parse(t))

    def test_frontier(self):
        h, o, b, c = next(d.panels())
        a = d.pool(o, c)
        self.assertEqual(len(a), 9)
        self.assertEqual(d.errors(a, None), [0.1875, 0.0625, 0])
        z = d.bench(a)
        self.assertLessEqual(d.value(z["best"]), d.value(z["safe"]))
        self.assertEqual(z["safe"][2], 0)
