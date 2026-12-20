import unittest
import pulse_cross as study


class TestStudy(unittest.TestCase):
    def test_disjoint(self):
        self.assertEqual([study.source(i) for i in range(8)], [4, 5, 6, 7, 0, 1, 2, 3])
        for i in range(8):
            self.assertEqual(study.source(study.source(i)), i)

    def test_no_history(self):
        cases = study.blank()
        self.assertTrue(all(len(t["log"]) == 1 for t in cases))
        self.assertEqual(len(cases), 8)
