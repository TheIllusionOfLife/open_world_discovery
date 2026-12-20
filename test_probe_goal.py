import unittest
import probe_goal as study


class TestStudy(unittest.TestCase):
    def test_strata(self):
        for i in range(12):
            w, c = study.case(i)
            v = study.values(w, c)
            self.assertEqual(sum(w["tests"][v.index(min(v))]) == 3, i < 6)
            self.assertEqual(v.count(min(v)), 1)

    def test_free(self):
        self.assertEqual(study.parse(" C "), "C")
        self.assertIsNone(study.parse("A or B"))
        self.assertIsNone(study.parse(""))
