import unittest
import probe_design as study


class TestStudy(unittest.TestCase):
    def test_labs(self):
        for i in range(12):
            w = study.lab(i)
            self.assertEqual(
                sorted(min(sum(c), 6 - sum(c)) for c in w["tests"]), [1, 2, 3]
            )
            self.assertEqual(len(w["future"]), 13)
            self.assertEqual(len(set(w["inputs"])), 3)

    def test_recovery(self):
        y = (1, 0, 0, 1, 0, 0)
        self.assertEqual(study.risk([y], [y]), 0)
        self.assertAlmostEqual(study.risk([y], []), 100 * 2 / 9)

    def test_no_peek(self):
        w = study.lab(0)
        self.assertEqual(study.prompt(w, ""), study.prompt(w | {"future": []}, ""))
