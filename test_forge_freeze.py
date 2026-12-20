import unittest
import forge_freeze as d


class TestStudy(unittest.TestCase):
    def test_nested(self):
        a, b = d.panel(d.data(), 0)
        self.assertEqual((len(a), len(b)), (192, 192))
        self.assertFalse({id(r) for r in a} & {id(r) for r in b})
        self.assertEqual(len(d.subset(a, 16)), 48)

    def test_summary(self):
        tr, _ = d.panel(d.data(), 1)
        self.assertEqual(d.changes("C", tr), [0, 0])

    def test_archive(self):
        ps = d.archive()
        self.assertEqual(len(ps), 8)
        self.assertTrue(all("shuffled" in t and "real" in t for t in ps))
