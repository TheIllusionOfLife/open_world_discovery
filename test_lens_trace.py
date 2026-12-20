import unittest
import lens_trace as study


class TestStudy(unittest.TestCase):
    def test_tag(self):
        self.assertEqual(
            study.tags([["a", 90], ["b", 91], ["c", 90], ["d", None], ["e", 88]]),
            ["improved", "worse", "tie", "invalid", "improved"],
        )
