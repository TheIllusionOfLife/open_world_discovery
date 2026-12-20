import unittest
import lens_direct as study


class TestStudy(unittest.TestCase):
    def test_selection(self):
        from lens_world import active
        from lens_start import start

        for i in (0, 4, 8, 12, 16, 20):
            self.assertEqual(set(study.columns(start(i))), set(active(i)))

    def test_budgets(self):
        g = study.field()
        self.assertEqual(len(g), 7)
        self.assertTrue(all(len(ts) == 8 for ts in g.values()))
