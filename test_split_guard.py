import unittest
import split_guard as d


class TestStudy(unittest.TestCase):
    def test_evidence(self):
        for h, o in d.worlds():
            bad, p, fail, keep, easy = d.evidence(h, o)
            self.assertEqual([x for x in o if d.f(bad, x) != o[x]], [fail])
            self.assertEqual(d.f(bad, p), 1)
            self.assertEqual(keep.count("1"), 2)
            self.assertEqual(easy.count("1"), 1)

    def test_regression(self):
        from split_pair import cases

        h, o = cases()[0]
        self.assertEqual(d.audit(h, o, "BD 11000"), [True, True, False, False])
        self.assertEqual(d.audit(h, o, "CD 11000"), [True, False, True, True])
        self.assertEqual(d.audit(h, o, ""), [False] * 4)
