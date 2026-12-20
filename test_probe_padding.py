import unittest
from relay import decode


class TestPadding(unittest.TestCase):
    def test_opt_in_only(self):
        self.assertIsNone(decode('"A"  ', "length", "json"))
        self.assertEqual(
            decode('"A"\n\n  \t  \t', "length", "json", allow_padding=True), "A"
        )
        for raw in ('"A', '"A"x', '"X"', '"A" "B"'):
            self.assertIsNone(decode(raw, "length", "json", allow_padding=True))
