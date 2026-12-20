import unittest
import retest_invent as d


class TestStudy(unittest.TestCase):
    def test_hidden(self):
        self.assertEqual(d.clue("0010", 2), d.clue("0000", 2))
        self.assertNotIn("10=", d.clue("0010", 2))

    def test_format(self):
        self.assertEqual(d.parse("0000 1010", 2), ["0000", "1010"])
        self.assertEqual(d.parse("0000 1010.", 2), [None, None])

    def test_partial(self):
        self.assertTrue(d.fits("0111", "0110", 3))
        self.assertFalse(d.fits(None, "0110", 3))
        self.assertTrue(d.fits("0110", "0110", 3))
