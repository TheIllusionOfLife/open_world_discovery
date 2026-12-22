import unittest
import after_practice as study


class TestStudy(unittest.TestCase):
    def test_freeze(self):
        self.assertEqual(study.decode("PQQ"), (0, 1, 1))
        self.assertIsNone(study.decode("PPQ"))
        self.assertIsNone(study.decode("PQR."))

    def test_regret(self):
        for i in range(12):
            r = study.diagnose(i, "PQR")
            self.assertGreaterEqual(r["best"], r["root"])
            self.assertGreaterEqual(r["root"], r["actual"])
            self.assertEqual(len(study.table(i)), 10)
