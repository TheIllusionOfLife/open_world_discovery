import unittest
import pulse_chatter as study


class TestStudy(unittest.TestCase):
    def test_timing(self):
        for i in range(8):
            self.assertEqual(
                [j for j in range(5, 9) if study.chat({"i": i}, j)], [5, 7]
            )
        self.assertEqual(study.chat({"i": 0}, 5), study.chat({"i": 1}, 7))

    def test_match(self):
        self.assertEqual(
            study.matches([["1 + c", 1], ["s", 2]], [["1+c", 1], ["c", 2]]), 1
        )
