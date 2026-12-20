import unittest
import shake_corrupt as study


class TestStudy(unittest.TestCase):
    def test_sign(self):
        from shake_plateau import saved
        from shake_diagnosis import feedback

        t = saved("plateau")["traces"][0]
        a = feedback(t)
        b = study.invert(a)
        self.assertEqual(a.split()[:-2], b.split()[:-2])
        self.assertEqual(float(a.split()[-2]), -float(b.split()[-2]))

    def test_tokens(self):
        x = "meaning does matter when writing this"
        self.assertCountEqual(study.scramble(x, 1).split(), x.split())
        self.assertNotEqual(study.scramble(x, 1), x)
