import unittest
import pulse_mask as study


class TestStudy(unittest.TestCase):
    def test_hidden(self):
        from pulse_onset import read, prompt

        st = read("closed")["states"][0]
        orig = prompt(st, "note")
        msg = study.hide(st, "note")
        self.assertNotIn(st["best"], msg)
        self.assertIn(str(st["log"][0][1]), msg)
        self.assertEqual(
            orig.split("Mean standardized")[1], msg.split("Mean standardized")[1]
        )

    def test_pair(self):
        from pulse_readers import letter

        self.assertEqual(letter({"i": 7}, 9, 2), letter({"i": 5}, 9))
