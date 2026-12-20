import unittest
import lens_route as study


class TestStudy(unittest.TestCase):
    def test_derangement(self):
        from lens_world import TARGET, domain

        self.assertEqual(sorted(map(study.shift, TARGET)), list(TARGET))
        for i in TARGET:
            self.assertNotEqual(domain(i), domain(study.shift(i)))
