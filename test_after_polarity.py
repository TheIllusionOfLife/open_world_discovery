import unittest
import after_polarity as study


class TestStudy(unittest.TestCase):
    def test_coding(self):
        for j in range(2):
            for i in range(12):
                r, t, old = study.case("test", i, j)
                self.assertAlmostEqual(study.score(r, t), [1, 0.95][j])
                self.assertEqual(t == old, (i + j) % 2 == 0)

    def test_unique_labels(self):
        self.assertEqual(
            len({study.page("dev", i, j) for i in range(12) for j in range(2)}), 24
        )
