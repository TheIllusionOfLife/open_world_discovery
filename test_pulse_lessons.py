import unittest
import pulse_lessons as study


class TestStudy(unittest.TestCase):
    def test_forbidden(self):
        for s in ("c * w", "Try x + p", "Use 10 bins", "x " * 25, "", "weight S."):
            self.assertFalse(study.valid(s))
        self.assertTrue(study.valid("Find a bend in the residual pattern."))

    def test_no_note(self):
        from pulse_onset import read
        from pulse_readers import NOTES

        t = read("after")["groups"]["hidden"][0]
        self.assertNotIn(NOTES[0], study.lesson(t))
