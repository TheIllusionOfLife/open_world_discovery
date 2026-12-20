import unittest
import pulse_readers as study


class TestStudy(unittest.TestCase):
    def test_letters(self):
        from pulse_onset import read

        self.assertEqual(len(set(study.NOTES)), 8)
        for t in read("closed")["states"]:
            self.assertEqual(study.letter(t, 10), "")
            self.assertEqual(study.letter(t, 9), study.NOTES[t["i"]])

    def test_swapping(self):
        for i in range(8):
            self.assertNotEqual(study.letter({"i": i}, 9), study.letter({"i": i}, 9, 2))
