import unittest
import lever_execute as d


class TestStudy(unittest.TestCase):
    def test_permute(self):
        for flags in d.FLAGS:
            prompt, order, keys = d.task(flags)
            self.assertEqual(sorted(order), list(range(8)))
            self.assertEqual(len(set(keys)), 6)
            self.assertEqual(sum(d.grade(" ".join(keys), order, keys)), 8)

    def test_bad(self):
        self.assertEqual(d.parse("AB XY", 2, "ABC", 2), [None, None])
        self.assertEqual(d.parse("0101", 1, "01", 4), ["0101"])

    def test_budget(self):
        self.assertFalse(d.answer(dict(reason="length", seconds=1, limit=90, raw="A")))
