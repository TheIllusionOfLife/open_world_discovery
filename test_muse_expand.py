import unittest
import muse_expand as d


class TestStudy(unittest.TestCase):
    def test_consistent(self):
        self.assertEqual(d.match(["010", "110", "011"], {0: "0"}), ["010", "011"])

    def test_losses(self):
        self.assertEqual(d.vote(["111", "000"]), "000")
        self.assertEqual(d.compare("000", "011", "001"), [1 / 3, 1 / 3, 1 / 3])

    def test_fallback(self):
        self.assertEqual(d.infer(["110"], {0: "0"}, ["001"]), "001")
