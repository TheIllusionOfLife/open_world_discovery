import unittest
import lens_shuffle as study


class TestStudy(unittest.TestCase):
    def test_same_marginals(self):
        from lens_reset import base
        from lens_miss import note

        for t in base():
            a = note(t).splitlines()[1:]
            b = study.changed(t, "miss").splitlines()[1:]
            self.assertEqual([v.split()[:-1] for v in a], [v.split()[:-1] for v in b])
            self.assertEqual(
                [v.split()[-1] for v in a[2:] + a[:2]], [v.split()[-1] for v in b]
            )
