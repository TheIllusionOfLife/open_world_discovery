import unittest
import pulse_repeat as study


class TestStudy(unittest.TestCase):
    def test_duplicate_note(self):
        from pulse_once import note

        for i in range(8):
            self.assertEqual(study.repeat({"i": i}, 7), note({"i": i}, 5))
            self.assertEqual(study.repeat({"i": i}, 8), "")

    def test_prefix(self):
        from pulse_onset import read

        for x, y in zip(study.fork(), read("once")["states"], strict=True):
            self.assertEqual(x["log"], y["log"][:6])
