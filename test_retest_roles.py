import unittest
import retest_roles as d


class TestStudy(unittest.TestCase):
    def test_opposite(self):
        self.assertEqual(sum(d.bits(0)), 4)
        for x, y in zip(d.bits(0), d.bits(1)):
            self.assertNotEqual(x, y)

    def test_perfect(self):
        out = [
            [d.fill(r, h, b) for (r, h), b in zip(d.CASES, d.bits(i))] for i in [0, 1]
        ]
        self.assertEqual(d.score(out), dict(exact=16, inverse=0, consistent=16, both=8))
        self.assertEqual(d.score([out[0], out[0]])["exact"], 8)

    def test_nohint(self):
        self.assertEqual(d.prompt("self", 0), d.prompt("self", 1))
        self.assertNotEqual(d.prompt("clerk", 0), d.prompt("clerk", 1))
