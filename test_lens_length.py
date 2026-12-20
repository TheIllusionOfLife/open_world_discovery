import unittest
import lens_length as study


class TestStudy(unittest.TestCase):
    def test_history(self):
        from lens_limit import base

        for t in base():
            a, b = [study.render(t, x) for x in (False, True)]
            self.assertEqual(
                a.split("Mean standardized")[1], b.split("Mean standardized")[1]
            )
            self.assertIn(t["log"][0][0], a)
            self.assertNotIn(t["log"][0][0], b)
            self.assertGreater(b.count(" pad"), a.count(" pad"))
