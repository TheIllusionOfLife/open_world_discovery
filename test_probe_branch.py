import unittest
import probe_branch as study


class TestStudy(unittest.TestCase):
    def test_room(self):
        for i in range(12):
            w = study.case(i)
            self.assertEqual(len(w["future"]), 12)
            self.assertGreaterEqual(study.bounds(w)[0] - study.bounds(w)[1], 1)

    def test_same_policy(self):
        from probe_design import risk

        w = study.case(0)
        self.assertAlmostEqual(
            study.play(w, [1, 1]), risk(w["future"], [w["first"], w["tests"][1]])
        )
