import unittest
import split_ballot as d


class TestStudy(unittest.TestCase):
    def test_options(self):
        rs = sum(d.read("author")["records"].values(), [])
        for e in set(d.seeds()):
            a = d.menu(e, rs)
            self.assertEqual(len(set(a)), 4)
            for t in a:
                self.assertTrue(d.parse(t))
                self.assertLessEqual(sum(x != y for x, y in zip(e, t)), 1)

    def test_swap(self):
        self.assertEqual(d.note(2, 1, "true"), d.note(1, 2, "false"))
        self.assertEqual(d.note(2, 1, "blank"), "")

    def test_delta(self):
        self.assertEqual(d.diff([3, 1], [1, 2]), (1, 0.5))
