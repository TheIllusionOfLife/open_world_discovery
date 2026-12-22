import unittest
import after_notes as study


class TestStudy(unittest.TestCase):
    def test_filter(self):
        for s in ["Check P.", "PQR", "1010", "a" * 241, study.QUESTIONS[0]]:
            self.assertEqual(study.clean(s), "")
        self.assertEqual(study.clean(" Check both outcomes. "), "Check both outcomes.")

    def test_identity(self):
        self.assertEqual(len({study.write(i, k) for i in range(12) for k in "ABC"}), 28)
