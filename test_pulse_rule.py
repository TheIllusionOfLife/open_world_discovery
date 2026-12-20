import unittest
import pulse_rule as study


class TestStudy(unittest.TestCase):
    def test_rank(self):
        self.assertEqual(study.rank({"s": [3, 2, 1], "c": [1, -2, 1]}), ["c", "s"])

    def test_budget(self):
        for i in range(8):
            xs = study.candidates(i)
            self.assertEqual(len(set(xs)), 8)
            self.assertEqual(len(xs), 8)

    def test_role_only(self):
        for concrete in (False, True):
            self.assertEqual(
                study.message(True, concrete),
                "I am a statistics tutor. " + study.message(False, concrete),
            )
