import unittest
import probe_rewire as study


class TestStudy(unittest.TestCase):
    def test_inverse(self):
        for m in study.MASKS:
            plan = [0, 5, 12]
            self.assertEqual(study.apply(study.apply(plan, m), m), plan)

    def test_donors(self):
        from probe_practice import partition, loss

        for g in study.GATES:
            good, bad = study.donors(g)
            self.assertLessEqual(
                loss(g, good, partition(g)[0]), loss(g, bad, partition(g)[0])
            )

    def test_missing(self):
        self.assertEqual(study.apply([None, 0, 1], 1), [None, 1, 0])

    def test_direct(self):
        q = study.message("AND", 6, "example")
        v = study.direct("AND", 6, "example")
        self.assertTrue(v.endswith(q))
        self.assertIn("No explanation", v)
