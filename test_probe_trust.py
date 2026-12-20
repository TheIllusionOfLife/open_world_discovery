import unittest
import probe_trust as study


class TestStudy(unittest.TestCase):
    def test_positions(self):
        for i in range(12):
            self.assertNotEqual(study.trust("A", i), study.trust("B", i))
        self.assertEqual(sum(study.trust("A", i) for i in range(12)), 6)

    def test_blind(self):
        a = study.message(0, True, True, False)
        self.assertEqual(a, study.message(0, True, False, False))
        self.assertNotEqual(
            study.message(0, True, True, True), study.message(0, True, False, True)
        )
